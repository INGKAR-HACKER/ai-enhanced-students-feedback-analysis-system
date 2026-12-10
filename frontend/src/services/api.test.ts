import {describe,it,expect,vi,afterEach} from 'vitest';
import {api,csrf,query,ApiError} from './api';
afterEach(()=>{vi.unstubAllGlobals();vi.useRealTimers()});
describe('API session boundary',()=>{
  it('adds cookie credentials and the CSRF token to requests',async()=>{document.cookie='campus_csrf=token-value';const fetcher=vi.fn().mockResolvedValue({ok:true,json:async()=>({saved:true})});vi.stubGlobal('fetch',fetcher);await api('/test',{method:'POST'});expect(fetcher).toHaveBeenCalledWith('/api/test',expect.objectContaining({credentials:'include',headers:expect.objectContaining({'X-CSRF-Token':'token-value'})}));expect(csrf()).toBe('token-value')});
  it('surfaces authorization errors instead of treating them as data',async()=>{vi.stubGlobal('fetch',vi.fn().mockResolvedValue({ok:false,status:403,json:async()=>({detail:'Forbidden'})}));await expect(api('/private')).rejects.toMatchObject({status:403,message:'Forbidden'})});
  it('encodes actual filters and omits empty values',()=>{expect(query({course:'A&B',empty:'',missing:null,page:2})).toBe('course=A%26B&page=2')});
  it('recovers a GET after the host returns a gateway error',async()=>{
    vi.useFakeTimers();const recovered=vi.fn();
    const fetcher=vi.fn().mockResolvedValueOnce(new Response('<html>Starting</html>',{status:502})).mockResolvedValueOnce(new Response(JSON.stringify({configured:true}),{headers:{'Content-Type':'application/json'}}));
    vi.stubGlobal('fetch',fetcher);const result=api('/ai/status',{},recovered);
    const checked=expect(result).resolves.toEqual({configured:true});await vi.runAllTimersAsync();await checked;
    expect(fetcher).toHaveBeenCalledTimes(2);expect(recovered).toHaveBeenCalled();
  });
  it('waits through an HTML wake-up page instead of parsing it as API data',async()=>{
    vi.useFakeTimers();const fetcher=vi.fn().mockResolvedValueOnce(new Response('<html>Waking</html>',{headers:{'Content-Type':'text/html'}})).mockResolvedValueOnce(new Response(JSON.stringify({items:[]})));
    vi.stubGlobal('fetch',fetcher);const checked=expect(api('/ai/summaries')).resolves.toEqual({items:[]});await vi.runAllTimersAsync();await checked;
  });
  it('recovers a temporary network failure on a read',async()=>{
    vi.useFakeTimers();const fetcher=vi.fn().mockRejectedValueOnce(new TypeError('Failed to fetch')).mockResolvedValueOnce(new Response(JSON.stringify({ok:true})));
    vi.stubGlobal('fetch',fetcher);const checked=expect(api('/auth/me')).resolves.toEqual({ok:true});await vi.runAllTimersAsync();await checked;
  });
  it('never replays a mutation after a gateway error',async()=>{
    const fetcher=vi.fn().mockResolvedValue(new Response('Starting',{status:503}));vi.stubGlobal('fetch',fetcher);
    await expect(api('/ai/summaries',{method:'POST',body:'{}'})).rejects.toMatchObject({status:503,message:expect.stringContaining('temporarily unavailable')});expect(fetcher).toHaveBeenCalledTimes(1);
  });
  it('does not retry authorization errors',async()=>{
    const fetcher=vi.fn().mockResolvedValue(new Response(JSON.stringify({detail:'Please sign in'}),{status:401}));vi.stubGlobal('fetch',fetcher);
    await expect(api('/ai/status')).rejects.toMatchObject({status:401,message:'Please sign in'});expect(fetcher).toHaveBeenCalledTimes(1);
  });
  it('cancels a pending recovery when the view is closed',async()=>{
    vi.useFakeTimers();const controller=new AbortController();const fetcher=vi.fn().mockResolvedValue(new Response('',{status:502}));vi.stubGlobal('fetch',fetcher);
    const checked=expect(api('/ai/status',{signal:controller.signal})).rejects.toMatchObject({name:'AbortError'});
    await vi.advanceTimersByTimeAsync(0);controller.abort();await checked;await vi.runAllTimersAsync();expect(fetcher).toHaveBeenCalledTimes(1);
  });
  it('stops retrying a persistent outage with a clear error',async()=>{
    vi.useFakeTimers();const fetcher=vi.fn().mockImplementation(()=>Promise.resolve(new Response('',{status:502})));vi.stubGlobal('fetch',fetcher);
    const checked=expect(api('/ai/status')).rejects.toMatchObject({status:502,message:expect.stringContaining('temporarily unavailable')});await vi.runAllTimersAsync();await checked;expect(fetcher.mock.calls.length).toBeLessThan(10);
  });
});
