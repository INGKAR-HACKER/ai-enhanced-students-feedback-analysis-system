import {test,expect} from '@playwright/test';

test('AI view reconnects after a temporary gateway failure',async({page})=>{
  let statusRequests=0;
  await page.route('**/api/**',async route=>{
    const path=new URL(route.request().url()).pathname;
    const send=(data:unknown)=>route.fulfill({status:200,contentType:'application/json',body:JSON.stringify(data)});
    if(path==='/api/auth/me')return send({id:'recovery-test-user',name:'Recovery Test Teacher',email:'teacher@example.edu',role:'teacher',active:true,language:'en',theme:'light',is_seed:true});
    if(path==='/api/ai/status'){
      if(++statusRequests===1)return route.fulfill({status:502,contentType:'text/html',body:'<html>Temporary gateway failure</html>'});
      return send({configured:true,provider:'builtin',builtin:true,local:false,model:'MiniLM + LFM2.5',queue:{},minimum_feedback:3,disclaimer:'AI interpretations require human review.'});
    }
    if(path==='/api/courses')return send({items:[{id:'recovery-test-course',code:'CS101',name:'Data Structures',semester:'Fall 2026'}],total:1});
    return send({items:[],total:0});
  });
  await page.goto('/app/ai');
  await expect(page.getByText('Reconnecting to the server… This can take about a minute.')).toBeVisible();
  await expect(page.getByText('AI provider configured',{exact:true})).toBeVisible({timeout:12000});
  await expect(page.getByText('We couldn’t load this view')).toHaveCount(0);
  await page.getByRole('combobox',{name:'Choose course for analysis'}).selectOption('recovery-test-course');
  await expect(page.getByRole('button',{name:'Generate course summary'})).toBeEnabled();
  expect(statusRequests).toBeGreaterThanOrEqual(2);
});
