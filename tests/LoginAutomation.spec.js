const { test, expect } = require('@playwright/test');

test('QWC Client App Login', async ({ page }) => {

    // Navigate to the application
    await page.goto('https://rahulshettyacademy.com/client');

    // Login
    await page.locator("#userEmail").fill("anshika@gmail.com");
    await page.locator("#userPassword").fill("Iamking@000");
    await page.locator("[value='Login']").click();

    // Wait until the first product card is visible
    await page.locator(".card-body b").first().waitFor();

    // Get all product titles
    const titles = await page.locator(".card-body b").allTextContents();

    // Print product titles
    console.log(titles);

});