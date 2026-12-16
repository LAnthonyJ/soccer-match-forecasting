// node --test tests/prediction-view.mjs
import test from 'node:test'
import assert from 'node:assert/strict'
import {api} from '../frontend/h5/api.js'
import {method,renderPrediction} from '../frontend/h5/views/prediction.js'

globalThis.window={location:{hash:'#/test'}}
function node(){
  const children=new Map()
  return {innerHTML:'',querySelectorAll:()=>[],querySelector(k){
    if(!children.has(k))children.set(k,node())
    return children.get(k)
  }}
}
const data={probabilities:{home:.5,draw:.3,away:.2},top_scorelines:[],over25:0,btts:null}
test('legacy fields never present a confidence or infer a mixture',()=>{
  assert.equal(method({confidence:1}),'')
  assert.match(method({prediction_mode:'model_only'}),/Model-only/)
  assert.match(method({prediction_mode:'blended',model_weight:0}),/0.0%/)
})
test('VIP renders once and remains after AI timeout',async()=>{
  const root=node(),box=root.querySelector('[data-vip]')
  let calls=0
  api.prediction=async()=>({data,meta:{tier:'vip'}})
  api.vipPrediction=api.analysis=async()=>{calls++;throw {status:503}}
  await renderPrediction(root,'x')
  assert.equal(calls,0)
  assert.match(box.innerHTML,/VIP data/)
  assert.match(box.innerHTML,/0.0%/)
  assert.match(box.innerHTML,/—/)
  const panel=box.querySelector('[data-ai]')
  await panel.querySelector('button').onclick()
  assert.equal(calls,1)
  assert.match(panel.innerHTML,/Retry/)
  assert.match(box.innerHTML,/VIP data/)
})
test('legacy supplement distinguishes expired, gated and temporary failures',async()=>{
  api.prediction=async()=>({data:{...data,btts:undefined,over25:undefined},meta:{tier:'basic'}})
  const r=node()
  await renderPrediction(r,'x')
  assert.match(r.querySelector('[data-vip]').innerHTML,/Unlock/)
  api.prediction=async()=>({data:{probabilities:{}}})
  for(const [status,code,message] of [[401,'',/sign in/],[403,'vip_required',/Unlock/],[403,'forbidden',/Retry/],[503,'',/Retry/]]){
    api.vipPrediction=async()=>{throw {status,code}}
    await renderPrediction(r,'x')
    assert.match(r.querySelector('[data-vip]').innerHTML,message)
  }
})
test('route change discards stale result',async()=>{
  const root=node()
  api.prediction=async()=>{window.location.hash='#/other';return {data}}
  await renderPrediction(root,'x')
  assert.doesNotMatch(root.innerHTML,/Most likely scores/)
})
