export class ApiError extends Error {
  constructor(public status:number, message:string){super(message)}
}
export const csrf = () => decodeURIComponent(document.cookie.split('; ').find(x=>x.startsWith('campus_csrf='))?.split('=')[1] || '');
const recoveryDelays=[2000,4000,8000,12000,20000,30000];
const temporaryStatuses=new Set([502,503,504]);
const unavailable='The server is temporarily unavailable. Please wait a moment and try again.';

function pause(milliseconds:number,signal?:AbortSignal|null):Promise<void>{
  return new Promise((resolve,reject)=>{
    const cleanup=()=>signal?.removeEventListener('abort',abort);
    const timer=setTimeout(()=>{cleanup();resolve()},milliseconds);
    const abort=()=>{clearTimeout(timer);cleanup();reject(new DOMException('Request cancelled','AbortError'))};
    signal?.addEventListener('abort',abort,{once:true});
    if(signal?.aborted)abort();
  });
}

export async function api<T=any>(path:string, options:RequestInit={},onRecovery?:()=>void):Promise<T>{
  const read=(options.method||'GET').toUpperCase()==='GET';
  for(let attempt=0;;attempt++){
    if(options.signal?.aborted)throw new DOMException('Request cancelled','AbortError');
    let response:Response;
    try{
      response=await fetch(`/api${path}`,{...options,credentials:'include',headers:{'Content-Type':'application/json','X-CSRF-Token':csrf(),...options.headers}});
    }catch(error){
      if(options.signal?.aborted)throw error;
      if(error instanceof TypeError){
        if(read&&attempt<recoveryDelays.length){onRecovery?.();await pause(recoveryDelays[attempt],options.signal);continue}
        throw new ApiError(0,'Cannot connect to the server. Check your connection and try again.');
      }
      throw error;
    }
    // A sleeping or restarting host can return a gateway error or an HTML
    // loading page. Retry reads only; never replay a submitted form or AI job.
    const warmingPage=response.ok&&response.headers?.get('content-type')?.includes('text/html');
    if(temporaryStatuses.has(response.status)||warmingPage){
      if(read&&attempt<recoveryDelays.length){onRecovery?.();await pause(recoveryDelays[attempt],options.signal);continue}
      throw new ApiError(warmingPage?503:response.status,unavailable);
    }
    if(!response.ok){
      let message=response.status>=500?'The server encountered an error. Please try again shortly.':'The request could not be completed';
      try{const data=await response.json(); message=typeof data.detail==='string'?data.detail:Array.isArray(data.detail)?data.detail.map((e:any)=>`${e.loc?.slice(1).join('.')}: ${e.msg}`).join('; '):message}catch{/* response may not be JSON */}
      throw new ApiError(response.status,message);
    }
    return response.json();
  }
}
export const mutate=(path:string,method:string,data?:unknown)=>api(path,{method,body:data===undefined?undefined:JSON.stringify(data)});
export function query(values:Record<string,unknown>){const p=new URLSearchParams();Object.entries(values).forEach(([k,v])=>{if(v!==''&&v!==null&&v!==undefined)p.set(k,String(v))});return p.toString()}
export async function downloadReport(format:'csv'|'pdf',filters:Record<string,unknown>){
  const response=await fetch(`/api/reports/${format}?${query(filters)}`,{credentials:'include'});
  if(!response.ok){let detail='Report could not be generated';try{detail=(await response.json()).detail}catch{}throw new Error(detail)}
  const url=URL.createObjectURL(await response.blob());const a=document.createElement('a');a.href=url;a.download=`campus-insight-report.${format}`;a.click();URL.revokeObjectURL(url);
}
