import{C as e,b as t,m as n,v as r,w as i}from"./index-BF4uPTeI.js";var a={name:`copy`,size:24,node:[[`rect`,{width:`14`,height:`14`,x:`8`,y:`8`,rx:`2`,ry:`2`,key:`17jyea`}],[`path`,{d:`M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2`,key:`zix9uf`}]]};a.node;var o=n(a),s=i(e(),1),c=r(),l={curl:e=>`curl ${e}/api/v1/check \\
  -H "X-API-Key: YOUR_KEY" \\
  -H "Content-Type: application/json" \\
  -d '{"text": "Your account will be blocked, share OTP"}'`,Python:e=>`import httpx

result = httpx.post(
    "${e}/api/v1/check",
    headers={"X-API-Key": "YOUR_KEY"},
    json={"text": "Your account will be blocked, share OTP"},
).json()

print(result["verdict"], result["score"])
for reason in result["reasons"]:
    print("-", reason["title"]["en"])`,JavaScript:e=>`const response = await fetch("${e}/api/v1/check", {
  method: "POST",
  headers: { "X-API-Key": "YOUR_KEY", "Content-Type": "application/json" },
  body: JSON.stringify({ text: "Your account will be blocked, share OTP" }),
});
const { verdict, score, reasons } = await response.json();`},u=[[`POST`,`/api/v1/check`,`Check one message`],[`POST`,`/api/v1/check/batch`,`Check up to 50 messages, API key needed`],[`POST`,`/api/v1/reports`,`Report a scam message`],[`GET`,`/api/v1/campaigns`,`List public scams, with search and filters`],[`GET`,`/api/v1/statistics`,`Totals, trends, states and hours`],[`GET`,`/api/v1/statistics/export.csv`,`Daily totals for Excel or Power BI`],[`WS`,`/ws/live`,`New reports as they arrive`]];function d(){let[e,n]=s.useState(`curl`),[r,i]=s.useState(!1),a=l[e](location.origin);return c.jsxs(`main`,{id:`main`,className:`wrap band split`,lang:`en`,children:[c.jsxs(`section`,{children:[c.jsx(`h1`,{children:`Scam checks for your own app`}),c.jsx(`p`,{className:`lead`,children:`Send a message, get a verdict, a score from 0 to 100, and reasons in four languages. Messages are not saved.`}),c.jsxs(`div`,{className:`actions`,children:[c.jsx(t,{className:`button primary`,to:`/account`,children:`Get an API key`}),c.jsx(`a`,{className:`button`,href:`/docs`,children:`Open the full reference`})]}),c.jsxs(`div`,{className:`codebox`,children:[c.jsx(`div`,{className:`segments`,role:`group`,"aria-label":`Language`,children:Object.keys(l).map(t=>c.jsx(`button`,{"aria-pressed":t===e,onClick:()=>{n(t),i(!1)},children:t},t))}),c.jsxs(`button`,{className:`link`,onClick:()=>navigator.clipboard?.writeText(a).then(()=>i(!0)),children:[c.jsx(o,{size:16,"aria-hidden":`true`}),r?`Copied`:`Copy`]}),c.jsx(`pre`,{children:a})]})]}),c.jsxs(`aside`,{children:[c.jsxs(`div`,{children:[c.jsx(`h2`,{children:`What you get back`}),c.jsx(`pre`,{children:`{
  "verdict": "high",
  "score": 86,
  "category": "bank",
  "reasons": [
    {
      "id": "asks_secret",
      "title": { "en": "Asks for a secret code" },
      "spans": [[30, 39]]
    }
  ]
}`})]}),c.jsxs(`div`,{children:[c.jsx(`h2`,{children:`Limits`}),c.jsx(`p`,{children:`120 checks a minute with a key, 30 without one. Over the limit you get status 429 and a Retry-After header.`})]})]}),c.jsxs(`div`,{className:`wide`,children:[c.jsx(`h2`,{children:`Endpoints`}),c.jsx(`div`,{className:`scroll`,children:c.jsx(`table`,{children:c.jsx(`tbody`,{children:u.map(([e,t,n])=>c.jsxs(`tr`,{children:[c.jsx(`td`,{children:c.jsx(`code`,{children:e})}),c.jsx(`td`,{children:c.jsx(`code`,{children:t})}),c.jsx(`td`,{children:n})]},t))})})})]})]})}export{d as Developers};