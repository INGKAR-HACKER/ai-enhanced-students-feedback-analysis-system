import {test,expect} from '@playwright/test';

test('teacher can read a completed local summary and its supporting feedback',async({page})=>{
  test.skip(!process.env.DEMO_PASSWORD,'Requires a seeded local database with a verified local summary');
  await page.goto('/login');
  await page.getByLabel('Email address',{exact:true}).fill('teacher@example.edu');
  await page.getByLabel('Password',{exact:true}).fill(process.env.DEMO_PASSWORD!);
  await page.getByRole('button',{name:'Sign in',exact:true}).click();
  await expect(page).toHaveURL(/\/app\/dashboard/);
  await page.goto('/app/ai');
  await expect(page.getByText(/Local Ollama model: qwen3:1.7b/)).toBeVisible();
  await expect(page.getByRole('heading',{name:'Suggested next steps'}).first()).toBeVisible();
  await page.getByRole('button',{name:/Review supporting feedback/}).first().click();
  await expect(page.getByRole('dialog')).toBeVisible();
  await expect(page.getByRole('heading',{name:'Supporting student feedback'})).toBeVisible();
  await expect(page.getByRole('dialog').locator('.comment').first()).toBeVisible();
  await page.getByRole('button',{name:'Close dialog',exact:true}).click();
  await page.screenshot({path:'test-results/local-ai-teacher.png',fullPage:true});
});
