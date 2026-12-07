import {createContext,useCallback,useContext,useEffect,useState, type ReactNode} from 'react';
import {api,mutate} from '../services/api';
import type {User} from '../types';
type State={user:User|null;loading:boolean;setUser:(u:User|null)=>void;refresh:()=>Promise<void>;logout:()=>Promise<void>;notify:(message:string,error?:boolean)=>void};
const Context=createContext<State>(null!);
export const useApp=()=>useContext(Context);
export function AppProvider({children}:{children:ReactNode}){
  const [user,setUser]=useState<User|null>(null),[loading,setLoading]=useState(true),[toast,setToast]=useState<{message:string;error:boolean}|null>(null);
  const notify=useCallback((message:string,error=false)=>setToast({message,error}),[]);
  const refresh=useCallback(async()=>{try{setUser(await api('/auth/me'))}catch{setUser(null)}finally{setLoading(false)}},[]);
  useEffect(()=>{void refresh()},[refresh]);
  useEffect(()=>{if(!toast)return;const timer=setTimeout(()=>setToast(null),7000);return()=>clearTimeout(timer)},[toast]);
  useEffect(()=>{const mq=window.matchMedia('(prefers-color-scheme: dark)');const apply=()=>document.documentElement.dataset.theme=user?.theme==='dark'||(user?.theme==='system'&&mq.matches)?'dark':'light';apply();mq.addEventListener('change',apply);return()=>mq.removeEventListener('change',apply)},[user?.theme]);
  const logout=async()=>{await mutate('/auth/logout','POST');setUser(null)};
  return <Context.Provider value={{user,loading,setUser,refresh,logout,notify}}>{children}{toast&&<div role={toast.error?'alert':'status'} className={`toast ${toast.error?'danger':''}`}><span>{toast.message}</span><button className="icon-button" aria-label="Dismiss notification" onClick={()=>setToast(null)}>×</button></div>}</Context.Provider>
}
