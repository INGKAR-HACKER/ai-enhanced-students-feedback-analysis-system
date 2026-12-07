import {describe,it,expect,vi,afterEach} from 'vitest';
import {api,csrf,query,ApiError} from './api';
afterEach(()=>vi.unstubAllGlobals());
describe('API session boundary',()=>{
  it('adds cookie credentials and the CSRF token to requests',async()=>{document.cookie='campus_csrf=token-value';const fetcher=vi.fn().mockResolvedValue({ok:true,json:async()=>({saved:true})});vi.stubGlobal('fetch',fetcher);await api('/test',{method:'POST'});expect(fetcher).toHaveBeenCalledWith('/api/test',expect.objectContaining({credentials:'include',headers:expect.objectContaining({'X-CSRF-Token':'token-value'})}));expect(csrf()).toBe('token-value')});
  it('surfaces authorization errors instead of treating them as data',async()=>{vi.stubGlobal('fetch',vi.fn().mockResolvedValue({ok:false,status:403,json:async()=>({detail:'Forbidden'})}));await expect(api('/private')).rejects.toMatchObject({status:403,message:'Forbidden'})});
  it('encodes actual filters and omits empty values',()=>{expect(query({course:'A&B',empty:'',missing:null,page:2})).toBe('course=A%26B&page=2')});
});
