import {useCallback,useEffect,useState} from 'react';
import {api} from '../services/api';
export function useResource<T=any>(path:string){
  const [data,setData]=useState<T|null>(null),[loading,setLoading]=useState(true),[error,setError]=useState('');
  const [version,setVersion]=useState(0);
  const reload=useCallback(()=>setVersion(v=>v+1),[]);
  useEffect(()=>{let current=true;setLoading(true);setError('');api<T>(path).then(d=>{if(current)setData(d)}).catch(e=>{if(current)setError(e.message)}).finally(()=>{if(current)setLoading(false)});return()=>{current=false}},[path,version]);
  return {data,loading,error,reload,setData};
}
