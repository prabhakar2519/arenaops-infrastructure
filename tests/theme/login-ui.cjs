/* Offline checks of real FreeMarker output + pinned Keycloak assets. No server. */
const {chromium,expect}=require(process.env.PLAYWRIGHT_MODULE||'@playwright/test');
const fs=require('node:fs');
const path=require('node:path');
const assert=require('node:assert/strict');
const [theme,upstream,rendered,output]=process.argv.slice(2).map(p=>path.resolve(p));
const mime={'.html':'text/html','.css':'text/css','.js':'text/javascript','.svg':'image/svg+xml','.ttf':'font/ttf','.woff2':'font/woff2','.woff':'font/woff','.png':'image/png','.ico':'image/x-icon'};
(async()=>{
 fs.mkdirSync(output,{recursive:true});
 const browser=await chromium.launch({headless:true});
 const results=[];
 try{
 for(const colorScheme of ['light','dark'])for(const [width,height]of [[360,800],[390,844],[430,932],[768,1024],[1024,768],[1440,900],[844,390]]){
  const context=await browser.newContext({viewport:{width,height},colorScheme});
  const page=await context.newPage(),errors=[],missing=[];let submission;
  page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',async route=>{
   const url=new URL(route.request().url());let candidates=[];
   if(url.hostname==='theme.test'){
    if(url.pathname.startsWith('/fixture/'))candidates=[path.join(rendered,url.pathname.slice(9)+'.html')];
    else if(url.pathname.startsWith('/resources/')){
     const asset=url.pathname.slice(11);
     candidates=[path.join(theme,'resources',asset),path.join(upstream,'theme/keycloak.v2/login/resources',asset),path.join(upstream,'theme/base/login/resources',asset)];
    }else if(url.pathname.startsWith('/common/'))candidates=[path.join(upstream,'theme/keycloak/common/resources',url.pathname.slice(8))];
   }else if(url.hostname==='keycloak.test'&&route.request().method()==='POST'){
    submission={url:url.href,body:route.request().postData()};return route.fulfill({contentType:'text/html',body:'<p>Fixture submission accepted</p>'});
   }else if(url.hostname==='keycloak.test'&&url.pathname.endsWith('/reset-credentials'))candidates=[path.join(rendered,'reset.html')];
   const file=candidates.find(f=>fs.existsSync(f)&&fs.statSync(f).isFile());
   if(!file){missing.push(url.href);return route.fulfill({status:404,body:''});}
   await route.fulfill({body:fs.readFileSync(file),contentType:mime[path.extname(file)]||'application/octet-stream'});
  });
  const load=async variant=>{await page.goto('https://theme.test/fixture/'+variant);await page.evaluate(()=>document.fonts.ready);};
  const layout=async()=>{
   assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'Page overflow');
   assert(await page.locator('#arena-hero-heading').evaluate(el=>{
    const r=el.getBoundingClientRect(),x=r.x+r.width/2,y=r.y+r.height/2;
    if(y<0||y>innerHeight)return true;
    return el.contains(document.elementFromPoint(x,y));
   }),'Hero content is obscured by another layer');
   for(const locator of [page.locator('.pf-v5-c-login__main'),page.locator('#kc-login')]){
    if(!await locator.count())continue;const b=await locator.boundingBox();if(!b)continue;assert(b.x>=0&&b.x+b.width<=width,'Clipped card/action');
   }
  };
  await load('login');await layout();
  await expect(page.locator('#arena-hero-heading')).toHaveText('Run your sports business with confidence');
  const hero=await page.locator('#kc-header').boundingBox(),panel=await page.locator('.pf-v5-c-login__main').boundingBox();
  if(width>900){assert(hero.x+hero.width<=panel.x,'Desktop must use two separate columns');assert(panel.x>width/2,'Panel must float on the right');}
  else assert(hero.y+hero.height<=panel.y,'Mobile hero must stack above panel');
  assert.equal(await page.locator('.pf-v5-c-login').evaluate(el=>getComputedStyle(el).backgroundColor),'rgb(248, 250, 252)');
  await expect(page.locator('.arena-sports-art')).toHaveAttribute('aria-hidden','true');
  assert(await page.locator('#kc-header').evaluate(el=>{
   const text=Array.from(el.querySelectorAll('.arena-hero-copy>*')).filter(n=>n.getClientRects().length).map(n=>n.getBoundingClientRect());
   return Array.from(el.querySelectorAll('.arena-sport')).filter(n=>n.getClientRects().length).every(n=>{
    const r=n.getBoundingClientRect();return text.every(t=>r.right<=t.left||r.left>=t.right||r.bottom<=t.top||r.top>=t.bottom);
   });
  }),'Decorative sports overlap hero copy');
  assert.deepEqual(await page.locator('.arena-sports-art use').evaluateAll(els=>els.map(el=>el.getAttribute('href').split('#')[1])),['snooker','badminton','cricket','football','basketball','tennis']);
  await expect(page.locator('.arena-hero-subtitle')).toHaveText('Manage facilities, sessions, staff and customers—all in one place.');
  await expect(page.getByRole('heading',{name:'Sign in to your account'})).toBeVisible();
  await expect(page.locator('#kc-registration-container')).toHaveCount(0);
  assert.equal(await page.locator('.arena-brand img').evaluate(el=>el.complete&&el.naturalWidth>0),true);
  assert.equal(await page.evaluate(()=>document.fonts.check('16px Inter')),true);
  const form=page.locator('#kc-form-login');
  await expect(form).toHaveAttribute('method','post');await expect(form).toHaveAttribute('action',/https:\/\/keycloak.test\/auth\/login-actions\/authenticate\?session_code=fixture&execution=fixture/);
  const password=page.locator('#password'),toggle=page.getByRole('button',{name:'Show password',exact:true});
  await password.fill('synthetic-password');await toggle.click();await expect(password).toHaveAttribute('type','text');
  await expect(page.getByRole('button',{name:'Hide password',exact:true})).toBeVisible();
  await page.keyboard.press('Enter');await expect(password).toHaveAttribute('type','password');
  assert((await toggle.boundingBox()).height>=44);
  await page.locator('#username').focus();await page.keyboard.press('Tab');await expect(password).toBeFocused();
  await page.keyboard.press('Tab');await expect(toggle).toBeFocused();
  assert.notEqual(await toggle.evaluate(el=>getComputedStyle(el).outlineStyle),'none');
  await page.getByRole('link',{name:'Forgot Password?',exact:true}).click();
  await expect(page.locator('#kc-reset-password-form')).toBeVisible();await layout();
  if(width===1440||width===390)await page.screenshot({path:path.join(output,`reset-${width}x${height}-${colorScheme}.png`),fullPage:true});
  await load('login');
  await page.screenshot({path:path.join(output,`login-${width}x${height}-${colorScheme}.png`),fullPage:true});
  const background=await page.locator('.pf-v5-c-login__main').evaluate(el=>getComputedStyle(el).backgroundColor);
  assert.equal(background,'rgb(255, 255, 255)');
  for(const variant of ['invalid','global-error','username-hidden','remember-me','email-only','no-password','update-password','staff-setup','expired-link','verify-email','verify-email-action','setup-complete','error']){
   await load(variant);await layout();
   await expect(page.locator('#arena-hero-heading')).toBeVisible();
   await expect(page.locator('.arena-brand')).toHaveText('ArenaOps');
   if(width===1440||width===390)await page.screenshot({path:path.join(output,`${variant}-${width}x${height}-${colorScheme}.png`),fullPage:true});
   if(variant==='verify-email')await expect(page.getByRole('link',{name:'Click here'})).toHaveAttribute('href',/execution=fixture/);
   if(variant==='verify-email-action')await expect(page.locator('#kc-verify-email-form')).toHaveAttribute('method','post');
   if(variant==='error')await expect(page.locator('#kc-error-message')).toContainText('This action is no longer available.');
   if(variant==='setup-complete')await expect(page.locator('#kc-info-message')).toContainText('Your account setup steps are complete.');
   if(variant==='invalid'){await expect(page.getByText('Invalid username or password.',{exact:true})).toBeVisible();await expect(page.locator('#username')).toHaveAttribute('aria-invalid','true');}
   if(variant==='global-error')await expect(page.getByText('Your account is disabled. Contact your academy owner.',{exact:true})).toBeVisible();
   if(variant==='username-hidden'){await expect(page.locator('#username')).toHaveCount(0);await expect(password).toBeVisible();}
   if(variant==='remember-me')await expect(page.getByRole('checkbox',{name:'Remember me'})).toBeVisible();
   if(variant==='no-password')await expect(form).toHaveCount(0);
   if(variant==='update-password')await expect(page.locator('#kc-passwd-update-form')).toHaveAttribute('method','post');
   if(variant==='staff-setup')await expect(page.getByRole('link',{name:'Continue account setup',exact:true})).toHaveAttribute('href',/execution=fixture/);
   if(variant==='expired-link')await expect(page.locator('#kc-info-message').getByText(/This link has expired/)).toBeVisible();
  }
  await load('login');await page.locator('#username').fill('synthetic-owner@example.test');await password.fill('synthetic-password');await page.getByRole('button',{name:'Sign In',exact:true}).click();
  await expect(page.getByText('Fixture submission accepted')).toBeVisible();
  const body=new URLSearchParams(submission.body);assert.equal(body.get('username'),'synthetic-owner@example.test');assert.equal(body.get('password'),'synthetic-password');assert.equal(body.get('credentialId'),'fixture-credential');
  assert.deepEqual(errors,[]);assert.deepEqual(missing,[]);
  results.push({width,height,colorScheme,status:'passed',renderedStates:15,secureFormSubmission:true});
  console.log(`Passed ${width}x${height} ${colorScheme}`);
  await context.close();
 }
 }finally{await browser.close();fs.writeFileSync(path.join(output,'results.json'),JSON.stringify(results,null,2));}
 console.log(`Passed ${results.length} viewport/color combinations, 15 rendered states each. Synthetic form submission only; real identity sign-in is not tested.`);
})().catch(e=>{console.error(e);process.exitCode=1;});
