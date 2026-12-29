// 本地 headless Edge + Playwright 自动化、实际下载和三视口截图；非人工点击，不读取用户会话。
const fs = require('fs');
const path = require('path');
const { chromium } = require(process.env.ITIME_PLAYWRIGHT_MODULE || 'playwright');
const base = process.argv[2];
if (!base || base !== 'http://127.0.0.1:8766') throw new Error('仅允许实验回环地址');
const workspace = path.resolve(__dirname, '../..');
const runDate = process.argv[3] || '20261216';
if (!/^\d{8}$/.test(runDate)) throw new Error('实验日期必须为 8 位数字');
const evidence = path.join(workspace, `对抗实验/支撑证据/运行${runDate}`);
const output = path.join(evidence, 'browser');
fs.mkdirSync(output, {recursive:true});
if (fs.existsSync(path.join(output,'browser-results.json'))) throw new Error('证据已存在，拒绝覆盖');
const normal = JSON.parse(fs.readFileSync(path.join(evidence,'http/normal-flow.json'),'utf8'));
const credentials = JSON.parse(fs.readFileSync(path.join(workspace,`.tmp/itime-opponent/.runtime/itime-review-${runDate}/demo-credentials.json`),'utf8'));

(async()=>{
 const browser = await chromium.launch({channel:'msedge',headless:true});
 const context = await browser.newContext({viewport:{width:1440,height:1000},acceptDownloads:true});
 const page = await context.newPage();
 const errors = [];
 const results = {time_utc:new Date().toISOString(),browser:await browser.version(),automation:'Playwright',channel:'msedge',headless:true,screenshots:[],errors,downloads:[],viewports:[]};
 page.on('pageerror',e=>errors.push(e.message));
 await page.goto(base);
 await page.locator('#login [name=password]').fill(credentials.demo_operator);
 await page.locator('#login button').click();
 await page.locator('#workspace').waitFor({state:'visible'});
 // 不捕获已输入密码的登录界面；截图只在登录完成后采集。
 await page.locator('#model-mode').getByText('本地模拟',{exact:false}).waitFor();
 async function shot(name, locator){
  const filename=path.join(output,name);
  if(locator) await locator.screenshot({path:filename});
  else await page.screenshot({path:filename});
  results.screenshots.push(name);
 }
 await shot('01-desktop-workbench.png');
 await page.locator('#alert-filter [name=run_id]').fill(normal.runs[0].id);
 await page.locator('#alert-filter button[type=submit], #alert-filter button:not([type])').first().click();
 await page.waitForFunction(()=>document.querySelector('#alerts-list')?.textContent.includes('查看证据'));
 const evidenceButton=page.locator('#alerts-list button').filter({hasText:'证据'}).first();
 await evidenceButton.click();
 await page.waitForFunction(()=>document.querySelector('#evidence')?.textContent.includes('直接支撑事件'));
 const details=page.locator('#evidence details');
 if(await details.count()) await details.locator('summary').click();
 await shot('02-normal-flow-evidence.png',page.locator('#evidence'));
 results.normal_flow={visible_alert:normal.alerts[0][0].id,direct_event_ids:normal.alerts[0][0].event_ids,
                      dynamic_script_nodes:await page.locator('#evidence script,#evidence iframe').count()};

 await page.locator('#audit-filter [name=action]').fill('itime_export_fixture');
 await page.locator('#audit-filter button:not([type])').click();
 await page.waitForFunction(()=>document.querySelector('#audit-list')?.textContent.includes('itime_export_fixture'));
 await page.locator('#audit').scrollIntoViewIfNeeded();
 const statusBefore=await page.locator('#status').innerText();
 const downloadPromise=page.waitForEvent('download');
 await page.locator('#export-audit-csv').click();
 const download=await downloadPromise;
 const target=path.join(output,'downloaded-audit.csv');
 await download.saveAs(target);
 // 下载导航不触发 Playwright page.response；下载完成后独立读取同 URL 的分页头。
 const response=await context.request.get(download.url());
 results.downloads.push({suggested_filename:download.suggestedFilename(),url:download.url(),
       status:response.status(),export_headers:Object.fromEntries(Object.entries(response.headers()).filter(([k])=>k.startsWith('x-export-'))),
       data_rows:fs.readFileSync(target,'utf8').trimEnd().split(/\r?\n/).length-1,
       status_before:statusBefore,status_after:await page.locator('#status').innerText(),
       metadata_source:'下载后同会话再次 GET 相同 URL，筛选数据为固定 seed action，结果集不受 audit_export 影响',
       pagination_controls:await page.locator('#audit input[name=offset],#audit input[name=limit],#audit button').allTextContents()});
 await shot('03-audit-csv-download.png',page.locator('#audit'));
 for(const size of [{width:1440,height:1000},{width:768,height:1024},{width:390,height:844}]){
  await page.setViewportSize(size);
  await page.evaluate(()=>window.scrollTo(0,0));
  await shot(`04-viewport-${size.width}.png`);
  results.viewports.push({...size,document_width:await page.evaluate(()=>document.documentElement.scrollWidth)});
 }
 fs.writeFileSync(path.join(output,'browser-results.json'),JSON.stringify(results,null,2)+'\n');
 console.log(JSON.stringify(results,null,2));
 await browser.close();
})().catch(e=>{console.error(e.stack);process.exitCode=1});
