// Actual headless Edge downloads for fixed audit export; synthetic local data only.
const fs = require('fs');
const path = require('path');
const {chromium}=require(process.env.ITIME_PLAYWRIGHT_MODULE || 'playwright');
const root=path.resolve(__dirname,'../..');
const output=path.join(root,'对抗实验/支撑证据/复测20261227');
const creds=JSON.parse(fs.readFileSync(path.join(root,'.tmp/export-retest-20261227/credentials.json'),'utf8'));
(async()=>{
 const browser=await chromium.launch({channel:'msedge',headless:true});
 const context=await browser.newContext({viewport:{width:1440,height:1000},acceptDownloads:true});
 const page=await context.newPage();
 const result={browser:await browser.version(),headless:true,rounds:[],checks:[],errors:[]};
 page.on('pageerror',e=>result.errors.push(e.message));
 await page.goto('http://127.0.0.1:8877');
 await page.locator('#login [name=password]').fill(creds.demo_operator);
 await page.locator('#login button').click();
 await page.locator('#workspace').waitFor({state:'visible'});
 await page.locator('#audit-filter [name=action]').fill('course_export_fixture');
 await page.locator('#audit-filter button').filter({hasText:'筛选'}).click();
 for(let round=1;round<=2;round++){
   const data={round,pages:[]};
   for(let part=1;part<=2;part++){
    const downloading=page.waitForEvent('download');
    await page.locator(part===1?'#export-audit-csv':'#audit-export-next').click();
    const download=await downloading;
    const filename=`round-${round}-part-${part}.csv`;
    await download.saveAs(path.join(output,filename));
    await page.waitForFunction(n=>document.querySelector('#audit-export-status').textContent.includes(n),part===1?'剩余 5 条':'剩余 0 条');
    const status=await page.locator('#audit-export-status').innerText();
    const nextVisible=await page.locator('#audit-export-next').isVisible();
    data.pages.push({file:filename,suggested:download.suggestedFilename(),status,nextVisible});
    if(round===1)await page.locator('#audit').screenshot({path:path.join(output,part===1?'01-first-1000.png':'02-complete-1005.png')});
   }
   result.rounds.push(data);
 }
 await page.locator('#audit-filter-reset').click();
 result.checks.push({id:'filter-reset-clears-progress',passed:(await page.locator('#audit-export-status').innerText())==='' && !(await page.locator('#audit-export-next').isVisible())});
 await page.locator('#audit-filter [name=action]').fill('course_export_fixture');
 await page.locator('#audit-filter button').filter({hasText:'筛选'}).click();
 let failFirst=true;
 await page.route('**/api/audit/export?**',async route=>{
   if(failFirst){failFirst=false;await route.abort('failed');}else await route.continue();
 });
 await page.locator('#export-audit-csv').click();
 await page.locator('#audit-export-next').filter({hasText:'重试本页'}).waitFor({state:'visible'});
 const failureStatus=await page.locator('#audit-export-status').innerText();
 await page.locator('#audit').screenshot({path:path.join(output,'03-failure-retry.png')});
 const retrying=page.waitForEvent('download');await page.locator('#audit-export-next').click();
 const retry=await retrying;await retry.saveAs(path.join(output,'retry-first-page.csv'));
 await page.waitForFunction(()=>document.querySelector('#audit-export-status').textContent.includes('剩余 5 条'));
 result.checks.push({id:'failed-first-page-retry',failureStatus,retryFilename:retry.suggestedFilename(),status:await page.locator('#audit-export-status').innerText()});
 fs.writeFileSync(path.join(output,'browser-results.json'),JSON.stringify(result,null,2)+'\n');
 await browser.close();console.log(JSON.stringify(result,null,2));
})().catch(e=>{console.error(e.stack);process.exitCode=1});
