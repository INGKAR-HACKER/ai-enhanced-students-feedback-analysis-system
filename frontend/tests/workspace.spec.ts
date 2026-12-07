import {test,expect} from '@playwright/test';
const password=process.env.DEMO_PASSWORD;
test.skip(!password,'Set DEMO_PASSWORD for the isolated demonstration database');
for(const role of ['student','teacher','admin']){
  test(`${role} can sign in and open permitted workspace pages`,async({page})=>{
    await page.goto('/login');
    await page.getByLabel('Email address',{exact:true}).fill(`${role}@example.edu`);
    await page.getByLabel('Password',{exact:true}).fill(password!);
    await page.getByRole('button',{name:'Sign in',exact:true}).click();
    await expect(page).toHaveURL(/\/app\/dashboard/);
    await expect(page.getByRole('heading',{level:1})).toBeVisible();
    const paths=role==='admin'?['analytics','users','students','teachers','courses','departments','semesters','enrollments','moderation','surveys','ai-monitoring','reports','audit','system-settings']:role==='teacher'?['courses','feedback','ai','sentiment','recommendations','reports']:['courses','available','feedback','surveys'];
    for(const path of [...paths,'notifications','profile','settings']){
      await page.goto(`/app/${path}`);
      await expect(page.getByRole('heading',{level:1})).toBeVisible();
      await expect(page.getByText('We couldn’t load this view')).toHaveCount(0);
    }
    await page.goto('/app/dashboard');
    await page.screenshot({path:`test-results/${role}-dashboard.png`,fullPage:true});
  });
}
