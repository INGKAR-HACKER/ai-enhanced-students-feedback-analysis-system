export class ApiError extends Error {
  constructor(public status:number, message:string){super(message)}
}
export const csrf = () => decodeURIComponent(document.cookie.split('; ').find(x=>x.startsWith('campus_csrf='))?.split('=')[1] || '');
export async function api<T=any>(path:string, options:RequestInit={}):Promise<T>{
  const response=await fetch(`/api${path}`,{...options,credentials:'include',headers:{'Content-Type':'application/json','X-CSRF-Token':csrf(),...options.headers}});
  if(!response.ok){
    let message='The request could not be completed';
    try{const data=await response.json(); message=typeof data.detail==='string'?data.detail:Array.isArray(data.detail)?data.detail.map((e:any)=>`${e.loc?.slice(1).join('.')}: ${e.msg}`).join('; '):message}catch{/* response may not be JSON */}
    throw new ApiError(response.status,message);
  }
  return response.json();
}
export const mutate=(path:string,method:string,data?:unknown)=>api(path,{method,body:data===undefined?undefined:JSON.stringify(data)});
export function query(values:Record<string,unknown>){const p=new URLSearchParams();Object.entries(values).forEach(([k,v])=>{if(v!==''&&v!==null&&v!==undefined)p.set(k,String(v))});return p.toString()}
export async function downloadReport(format:'csv'|'pdf',filters:Record<string,unknown>){
  const response=await fetch(`/api/reports/${format}?${query(filters)}`,{credentials:'include'});
  if(!response.ok){let detail='Report could not be generated';try{detail=(await response.json()).detail}catch{}throw new Error(detail)}
  const url=URL.createObjectURL(await response.blob());const a=document.createElement('a');a.href=url;a.download=`campus-insight-report.${format}`;a.click();URL.revokeObjectURL(url);
}
