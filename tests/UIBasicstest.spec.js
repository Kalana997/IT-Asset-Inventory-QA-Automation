const { test, expect } = require('@playwright/test');

test('Browser Context Playwright test', async ({ browser }) => {

    const context = await browser.newContext();
    const page = await context.newPage();

    await page.goto("https://rahulshettyacademy.com/loginpagePractise/");
    console.log(await page.title());
});

test.only('Page Playwright test', async ({ page }) => {
const userName = page.locator("#username");
const signIn= page.locator("#signInBtn");
const password = page.locator("[type='password']");
await page.goto("https://rahulshettyacademy.com/loginpagePractise/");

//invaid login
await page.locator("#username").type("rahulshetty");
await page.locator("[type='password']").type("learning");
//await page.locator("#signInBtn").click();
await signIn.click();
console.log(await page.locator("[style*='block']").textContent());
await expect(page.locator("[style*='block']")).toContainText("Incorrect");


//valid login
await userName.fill("");
await password.fill("");

await userName.fill("rahulshettyacademy");
await password.fill("Learning@830$3mK2");
await signIn.click();
await page.waitForLoadState('networkidle');
console.log(await page.locator(".card-body a").nth(3).textContent());

});