<script setup>
import { ref } from 'vue'
import { api } from '../api'
const emit = defineEmits(['imported'])
const file=ref(null), preview=ref(null), busy=ref(false), error=ref(''), success=ref(false), confirmed=ref(false)
function selectFile(e){file.value=e.target.files[0]||null;preview.value=null;error.value='';success.value=false;confirmed.value=false}
async function send(apply){
 if(!file.value || busy.value || (apply && (!preview.value || !confirmed.value))) return
 busy.value=true;error.value='';success.value=false
 try { const form=new FormData();form.append('file',file.value);form.append('apply',String(apply));const {data}=await api.post('history-import/',form,{timeout:240000});preview.value=data;success.value=apply; if(apply)emit('imported') }
 catch(e){error.value=e.response?.data?.detail || 'Não foi possível confirmar a operação. Verifique o banco antes de repetir.'}
 finally {busy.value=false;confirmed.value=false}
}
const money=v=>Number(v).toLocaleString('pt-BR',{style:'currency',currency:'BRL'})
</script>
<template>
 <section aria-label="Importação de histórico comercial">
 <article class="panel history-import"><h2>Importar histórico</h2><p>Importe produtos, entradas de estoque, compras, vendas e despesas por XML do Comercializa.</p><p>Faça uma prévia antes de confirmar. A importação é transacional e preserva os registros existentes. Não aceita XML de NF-e diretamente.</p>
 <label>Selecionar arquivo<input type="file" accept=".xml,application/xml,text/xml" :disabled="busy" @change="selectFile" /></label>
 <button class="btn secondary" :disabled="!file || busy" @click="send(false)">{{busy?'Processando…':'Validar e visualizar'}}</button>
 <p v-if="error" role="alert" class="import-error">{{error}}</p>
 <div v-if="preview" class="import-preview"><h3>{{success?'Histórico gravado':'Prévia da importação'}}</h3><p>Lote: {{preview.batch_id}} · Origem: {{preview.origin==='simulated'?'Dados sintéticos — análise isolada':'Registros informados pelo responsável'}}</p>
 <div class="import-stats"><div>Produtos<strong>{{preview.products}}</strong></div><div>Compras<strong>{{preview.receipts}}</strong></div><div>Vendas<strong>{{preview.sales}}</strong></div><div>Despesas<strong>{{preview.expenses}}</strong></div><div>Faturamento<strong>{{money(preview.revenue)}}</strong></div></div>
 <template v-if="!success"><label class="import-confirm"><input type="checkbox" v-model="confirmed" :disabled="busy"/> Conferi a origem e os valores. Autorizo a gravação no banco configurado.</label><button class="btn primary" :disabled="busy||!confirmed" @click="send(true)">Confirmar importação</button></template>
 <p v-else role="status">Importação concluída. Os dados foram gravados no banco.</p></div>
 </article></section>
</template>
<style scoped>
.history-import{display:grid;gap:1rem;max-width:950px}.history-import label{display:grid;gap:.5rem}.history-import input[type=file]{max-width:100%}.history-import button{justify-self:start}.import-preview{border-top:1px solid var(--border,#aab8c0);padding-top:1rem;display:grid;gap:1rem}.import-stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(110px,1fr));gap:.7rem}.import-stats>div{padding:.8rem;border:1px solid var(--border,#aab8c0);border-radius:9px;display:grid;gap:.4rem}.import-stats strong{font-size:1.2rem}.history-import .import-confirm{display:flex;align-items:center;gap:.5rem}.import-error{color:#b43a32}
</style>
