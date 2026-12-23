import {getStore} from '@netlify/blobs'
import {createHash} from 'node:crypto'
export default async req=>{
 const reply=(v,status=200)=>Response.json(v,{status,headers:{'Cache-Control':'no-store'}})
 const db=getStore({name:'iraq-visits-v1',consistency:'strong'})
 const post=req.method==='POST'
 if(!post&&req.method!=='GET')return reply({},405)
 let key
 if(post){
 if(req.headers.get('origin')!=='https://iraq-explore.netlify.app'||req.headers.get('content-type')!=='application/json')return reply({},403)
 const id=await req.text()
 if(!/^[0-9a-f]{32}$/.test(id))return reply({},400)
 key=createHash('sha256').update(id).digest('hex').slice(0,24)
 }
 for(let n=0;n<7;n++){
 const hit=await db.getWithMetadata('totals',{type:'json'})
 const data=hit?.data||{people:{},views:0}
 if(post){
 data.people[key]=1;data.views++
 const res=await db.setJSON('totals',data,hit?{onlyIfMatch:hit.etag}:{onlyIfNew:true})
 if(!res.modified)continue
 }
 return reply({visitors:Object.keys(data.people).length,views:data.views})
 }
 return reply({},503)
}
export const config={path:'/api/visits',rateLimit:{windowSize:60,windowLimit:60,aggregateBy:['ip']}}
