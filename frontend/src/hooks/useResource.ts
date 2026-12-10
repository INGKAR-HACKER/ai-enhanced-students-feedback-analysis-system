import {useCallback,useEffect,useState} from 'react';
import {api} from '../services/api';
export function useResource<T=any>(path:string){
  const [data,setData]=useState<T|null>(null),[loading,setLoading]=useState(true),[error,setError]=useState('');
  const [recovering,setRecovering]=useState(false);
  const [version,setVersion]=useState(0);
  const reload=useCallback(()=>setVersion(v=>v+1),[]);
  useEffect(()=>{let current=true;const controller=new AbortController();setLoading(true);setRecovering(false);setError('');api<T>(path,{signal:controller.signal},()=>{if(current)setRecovering(true)}).then(d=>{if(current)setData(d)}).catch(e=>{if(current)setError(e.message)}).finally(()=>{if(current){setLoading(false);setRecovering(false)}});return()=>{current=false;controller.abort()}},[path,version]);
  return {data,loading,recovering,error,reload,setData};
}
