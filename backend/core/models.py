from decimal import Decimal
from django.db import models
from django.core.serializers.json import DjangoJSONEncoder
from django.conf import settings


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Product(models.Model):
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True, default="")
    category = models.ForeignKey(
        Category, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="products"
    )
    sku = models.CharField(max_length=50, unique=True, blank=True, null=True)
    purchase_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    sale_price = models.DecimalField(max_digits=10, decimal_places=2)
    stock = models.PositiveIntegerField(default=0)
    minimum_stock = models.PositiveIntegerField(default=0)
    expiration_date = models.DateField(null=True, blank=True)
    perishable = models.BooleanField(default=False)
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    image_updated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["name"]

    @property
    def margin(self):
        if not self.sale_price:
            return Decimal("0")
        return self.sale_price - self.purchase_price

    def __str__(self):
        return self.name


class ProductImage(models.Model):
    """Uma imagem JPEG de até 100 KB por produto, persistida no PostgreSQL.

    Nunca gravar no disco efêmero do Render. Os bytes não são serializados nas
    listas de produtos; são devolvidos somente pelo endpoint autenticado.
    """
    product = models.OneToOneField(Product, on_delete=models.CASCADE, related_name='image_record')
    data = models.BinaryField()
    filename = models.CharField(max_length=100)
    size = models.PositiveIntegerField()
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.filename


class Sale(models.Model):
    class Channel(models.TextChoices):
        UNSPECIFIED = 'unspecified', 'Não informado'
        RETAIL = 'varejo', 'Varejo'
        WHOLESALE = 'atacado', 'Atacado'

    channel = models.CharField(max_length=12, choices=Channel.choices, default=Channel.UNSPECIFIED)
    is_simulated = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    discount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    canceled_at = models.DateTimeField(null=True, blank=True, db_index=True)
    cancellation_reason = models.CharField(max_length=255, blank=True, default='')
    canceled_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                    on_delete=models.SET_NULL, related_name='canceled_sales')

    @property
    def refunded_amount(self):
        # Valor de reembolso contabilizado; não dispara pagamento externo.
        return self.total if self.canceled_at else Decimal('0')

    @property
    def subtotal(self):
        return sum((item.subtotal for item in self.items.all()), Decimal("0"))

    @property
    def total(self):
        return max(self.subtotal - self.discount, Decimal("0"))

    def __str__(self):
        return f"Venda #{self.pk}"


class SaleItem(models.Model):
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="sale_items")
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    # Custo total congelado na data da venda, mesmo quando o preço da compra mudar.
    cost_total = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)

    @property
    def subtotal(self):
        return self.unit_price * self.quantity


class StockMovement(models.Model):
    """Trilha de auditoria imutável de vendas e ajustes de estoque."""

    class Reason(models.TextChoices):
        SALE = "sale", "Venda"
        REVERSAL = "reversal", "Estorno de venda"
        ADJUSTMENT = "adjustment", "Ajuste manual"

    class Justification(models.TextChoices):
        RECEIPT = "recebimento", "Recebimento"
        RETURN = "devolucao", "Devolução"
        DAMAGE = "avaria", "Avaria / quebra"
        DISCARD = "perda", "Descarte / vencimento"
        INVENTORY = "inventario", "Acerto de inventário"
        OTHER = "outro", "Outro"

    justification = models.CharField(max_length=30, choices=Justification.choices, blank=True, default="")
    product = models.ForeignKey(
        Product, on_delete=models.PROTECT, related_name="stock_movements"
    )
    sale = models.ForeignKey(
        Sale, on_delete=models.PROTECT, related_name="stock_movements",
        null=True, blank=True,
    )
    delta = models.IntegerField()
    stock_before = models.PositiveIntegerField()
    stock_after = models.PositiveIntegerField()
    reason = models.CharField(max_length=20, choices=Reason.choices)
    note = models.CharField(max_length=255, blank=True)
    unit_cost = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return f"{self.product}: {self.delta:+d} ({self.get_reason_display()})"


class StockLot(models.Model):
    """Lote recebido com validade própria. O saldo total continua em Product.stock."""
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="lots")
    expiration_date = models.DateField(null=True, blank=True)
    # Preço de aquisição imutável deste recebimento, separado do preço de tabela.
    unit_cost = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    received_quantity = models.PositiveIntegerField()
    quantity = models.PositiveIntegerField()
    receipt_movement = models.ForeignKey(StockMovement, on_delete=models.PROTECT, related_name="received_lots", null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["expiration_date", "id"]

    def __str__(self):
        return f"{self.product.name} — {self.expiration_date or 'sem validade'} ({self.quantity})"


class StockLotAllocation(models.Model):
    """Registro de qual lote foi baixado por venda/ajuste."""
    movement = models.ForeignKey(StockMovement, on_delete=models.PROTECT, related_name="lot_allocations")
    lot = models.ForeignKey(StockLot, on_delete=models.PROTECT, related_name="allocations")
    quantity = models.PositiveIntegerField()


class IdempotencyRecord(models.Model):
    """Confirmações persistidas de POST; evitam operações duplicadas após timeout."""
    key = models.CharField(max_length=100, primary_key=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, blank=True)
    path = models.CharField(max_length=240)
    request_hash = models.CharField(max_length=64)
    response_status = models.PositiveSmallIntegerField()
    response_body = models.JSONField(default=dict, encoder=DjangoJSONEncoder)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = 'Operação idempotente'
        verbose_name_plural = 'Operações idempotentes'


class FinancialEntry(models.Model):
    """Lançamento financeiro manual auditável (não confirma pagamento bancário).

    Despesas operacionais afetam o resultado do período; investimentos em
    ativos não são despesas imediatas. Aquisições de estoque são inferidas dos
    recebimentos, nunca duplicadas neste modelo.
    """
    class Kind(models.TextChoices):
        EXPENSE = 'expense', 'Despesa operacional'
        INVESTMENT = 'investment', 'Investimento em ativo'

    class Category(models.TextChoices):
        RENT = 'aluguel', 'Aluguel'
        SALARIES = 'pessoal', 'Pessoal'
        TAX = 'tributos', 'Tributos e taxas'
        FREIGHT = 'frete', 'Frete'
        UTILITIES = 'contas', 'Água, energia e internet'
        MARKETING = 'marketing', 'Marketing'
        MAINTENANCE = 'manutencao', 'Manutenção'
        EQUIPMENT = 'equipamentos', 'Equipamentos'
        OTHER = 'outros', 'Outros'

    kind = models.CharField(max_length=16, choices=Kind.choices)
    category = models.CharField(max_length=30, choices=Category.choices)
    description = models.CharField(max_length=200)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    entry_date = models.DateField(db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                   on_delete=models.SET_NULL, related_name='financial_entries')
    voided_at = models.DateTimeField(null=True, blank=True, db_index=True)
    voided_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                  on_delete=models.SET_NULL, related_name='voided_financial_entries')

    class Meta:
        ordering = ['-entry_date', '-id']
        indexes = [models.Index(fields=['kind', 'entry_date'], name='fin_kind_date_idx')]

    def __str__(self):
        return f'{self.get_kind_display()}: {self.description} — R$ {self.amount}'


class HistoricalImport(models.Model):
    batch_id = models.CharField(max_length=80, unique=True)
    sha256 = models.CharField(max_length=64, unique=True)
    origin = models.CharField(max_length=12, choices=[('simulated','Sintético'),('recorded','Registrado')])
    created_at = models.DateTimeField(auto_now_add=True)
