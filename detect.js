// Rules are sourced from skills/maskkeep/scripts/maskkeep.py.
const MaskKeep = (() => {
  'use strict';
  const rules = {
  "priority": [
    "SECRET",
    "IBAN",
    "CARD",
    "EG_NID",
    "SA_ID",
    "PHONE",
    "EMAIL"
  ],
  "gov": [
    "01",
    "02",
    "03",
    "04",
    "11",
    "12",
    "13",
    "14",
    "15",
    "16",
    "17",
    "18",
    "19",
    "21",
    "22",
    "23",
    "24",
    "25",
    "26",
    "27",
    "28",
    "29",
    "31",
    "32",
    "33",
    "34",
    "35",
    "88"
  ],
  "countries": {
    "EG": 29,
    "SA": 24,
    "AE": 23,
    "JO": 30,
    "KW": 30,
    "BH": 22,
    "QA": 29,
    "LB": 28,
    "MA": 28,
    "TN": 24,
    "DZ": 26,
    "IQ": 23,
    "OM": 23,
    "DE": 22,
    "FR": 27,
    "GB": 22,
    "ES": 24,
    "IT": 27,
    "NL": 18
  },
  "secret": "(?<![A-Za-z0-9_])(?:sk-ant-[A-Za-z0-9_-]+|sk-[A-Za-z0-9_-]{20,}|AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}|[sr]k_(?:live|test)_[A-Za-z0-9]{16,}|egy_[sp]k_(?:live|test)_[A-Za-z0-9_-]{8,}|xox[baprs]-[A-Za-z0-9-]{10,}|AIza[0-9A-Za-z_-]{35}|eyJ[A-Za-z0-9_-]{5,}\\.eyJ[A-Za-z0-9_-]{5,}\\.[A-Za-z0-9_-]{5,})(?![A-Za-z0-9_])",
  "pem": "-----BEGIN ([A-Z0-9 ]{0,60}PRIVATE KEY)-----[\\s\\S]{0,8192}?-----END \\1-----",
  "iban": "(?<![A-Za-z0-9])(?:EG[0-9]{2}(?:(?:[ \\t]+(?:\\r?\\n[ \\t]*)?|\\r?\\n)?[A-Z0-9]){25}|SA[0-9]{2}(?:(?:[ \\t]+(?:\\r?\\n[ \\t]*)?|\\r?\\n)?[A-Z0-9]){20}|AE[0-9]{2}(?:(?:[ \\t]+(?:\\r?\\n[ \\t]*)?|\\r?\\n)?[A-Z0-9]){19}|JO[0-9]{2}(?:(?:[ \\t]+(?:\\r?\\n[ \\t]*)?|\\r?\\n)?[A-Z0-9]){26}|KW[0-9]{2}(?:(?:[ \\t]+(?:\\r?\\n[ \\t]*)?|\\r?\\n)?[A-Z0-9]){26}|BH[0-9]{2}(?:(?:[ \\t]+(?:\\r?\\n[ \\t]*)?|\\r?\\n)?[A-Z0-9]){18}|QA[0-9]{2}(?:(?:[ \\t]+(?:\\r?\\n[ \\t]*)?|\\r?\\n)?[A-Z0-9]){25}|LB[0-9]{2}(?:(?:[ \\t]+(?:\\r?\\n[ \\t]*)?|\\r?\\n)?[A-Z0-9]){24}|MA[0-9]{2}(?:(?:[ \\t]+(?:\\r?\\n[ \\t]*)?|\\r?\\n)?[A-Z0-9]){24}|TN[0-9]{2}(?:(?:[ \\t]+(?:\\r?\\n[ \\t]*)?|\\r?\\n)?[A-Z0-9]){20}|DZ[0-9]{2}(?:(?:[ \\t]+(?:\\r?\\n[ \\t]*)?|\\r?\\n)?[A-Z0-9]){22}|IQ[0-9]{2}(?:(?:[ \\t]+(?:\\r?\\n[ \\t]*)?|\\r?\\n)?[A-Z0-9]){19}|OM[0-9]{2}(?:(?:[ \\t]+(?:\\r?\\n[ \\t]*)?|\\r?\\n)?[A-Z0-9]){19}|DE[0-9]{2}(?:(?:[ \\t]+(?:\\r?\\n[ \\t]*)?|\\r?\\n)?[A-Z0-9]){18}|FR[0-9]{2}(?:(?:[ \\t]+(?:\\r?\\n[ \\t]*)?|\\r?\\n)?[A-Z0-9]){23}|GB[0-9]{2}(?:(?:[ \\t]+(?:\\r?\\n[ \\t]*)?|\\r?\\n)?[A-Z0-9]){18}|ES[0-9]{2}(?:(?:[ \\t]+(?:\\r?\\n[ \\t]*)?|\\r?\\n)?[A-Z0-9]){20}|IT[0-9]{2}(?:(?:[ \\t]+(?:\\r?\\n[ \\t]*)?|\\r?\\n)?[A-Z0-9]){23}|NL[0-9]{2}(?:(?:[ \\t]+(?:\\r?\\n[ \\t]*)?|\\r?\\n)?[A-Z0-9]){14})(?![A-Za-z0-9])",
  "numbers": [
    "(?<!\\p{Nd})[0-9]{10,19}(?!\\p{Nd})",
    "(?<!\\p{Nd})[0-9]{4}([ \\u00a0\\u2007\\u202f-])[0-9]{4}\\1[0-9]{4}\\1[0-9]{4}(?!\\p{Nd})",
    "(?<!\\p{Nd})[23]([ \\u00a0\\u2007\\u202f-])[0-9]{6}\\1[0-9]{2}\\1[0-9]{5}(?!\\p{Nd})",
    "(?<!\\p{Nd})[23][0-9]{3}([ \\u00a0\\u2007\\u202f-])[0-9]{4}\\1[0-9]{4}\\1[0-9]{2}(?!\\p{Nd})",
    "(?<!\\p{Nd})[12]([ \\u00a0\\u2007\\u202f-])[0-9]{8}\\1[0-9](?!\\p{Nd})",
    "(?<!\\p{Nd})[12]([ \\u00a0\\u2007\\u202f-])[0-9]{4}\\1[0-9]{4}\\1[0-9](?!\\p{Nd})"
  ],
  "email": "(?<![A-Za-z0-9.!#$%&'*+/=?^_`{|}~-])[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(?:\\.[A-Za-z0-9-]+)*\\.[A-Za-z]{2,}(?![A-Za-z0-9_-])",
  "phone": "(?<![\\p{L}\\p{N}_+\\-])(?:(?:\\+|00)[1-9](?:[ ()-]?[0-9]){8,13}|01[0125](?:[ -]?[0-9]){8}|05(?:[ -]?[0-9]){8})(?![\\p{L}\\p{N}_\\-])",
  "ids": "(?<![\\p{L}\\p{N}_])(?:national id|nid|iqama|id number|identity|passport|رقم قومي|الرقم القومي|هوية|الهوية|إقامة|اقامة|بطاقة|جواز|رقم الهوية)(?![\\p{L}\\p{N}_])",
  "phones": "(?<![\\p{L}\\p{N}_])(?:phone|mobile|tel|whatsapp|هاتف|موبايل|جوال|تليفون|واتساب)(?![\\p{L}\\p{N}_])"
};
  const rx = (s, flags='gu') => new RegExp(s, flags);
  const id = rx(rules.ids,'iu'), phone = rx(rules.phones,'iu');
  const digits = s => s.replace(/[٠-٩۰-۹]/gu,c=>c.charCodeAt(0)&15);
  function luhn(value) {
    const parts = [...value].map((d,i) => {
      const v = +d * ((value.length-i)%2 ? 1 : 2);
      return v > 9 ? v-9 : v;
    });
    const sum = parts.reduce((a,b)=>a+b,0);
    return {parts,sum,remainder:sum%10};
  }
  function card(s) {
    const n=s.length, a=+s.slice(0,2), b=+s.slice(0,3), c=+s.slice(0,4);
    return (s[0]==='4' && [13,16,19].includes(n)) ||
      (n===16 && (a>=51 && a<=55 || c>=2221 && c<=2720)) ||
      (n===15 && [34,37].includes(a)) ||
      (n>=16 && n<=19 && (c===6011 || [65,62,35].includes(a) || b>=644 && b<=649));
  }
  function iban(s) {
    const expanded=(s.slice(4)+s.slice(0,4)).replace(/[A-Z]/g,c=>c.charCodeAt(0)-55);
    let remainder=0;
    for (const d of expanded) remainder=(remainder*10 + +d)%97;
    return {expanded,remainder};
  }
  function egypt(s) {
    if (!/^[23]\d{13}$/.test(s) || !rules.gov.includes(s.slice(7,9))) return false;
    const month=+s.slice(3,5), day=+s.slice(5,7);
    const date=new Date(Date.UTC((s[0]==='2'?1900:2000)+ +s.slice(1,3),month-1,day));
    return date.getUTCMonth()===month-1 && date.getUTCDate()===day;
  }
  function scan(input) {
    const s=digits(input), chars=Array.from(s), original=Array.from(input);
    // Python offsets count Unicode code points. Match indices in JS count UTF-16 units.
    const pos=[];
    for(let i=0,k=0;i<chars.length;i++){pos[k]=i;k+=chars[i].length}
    pos[s.length]=chars.length;
    const candidates=[], checks=[];
    function add(type,m,ctx=null,base='medium'){
      const start=pos[m.index], end=pos[m.index+m[0].length];
      let confidence='high';
      if(ctx){
        const left=chars.slice(Math.max(0,start-40),start).join('').split('\n').pop();
        const right=chars.slice(end,end+40).join('').split('\n')[0];
        if(!ctx.test((left+' '+right).toLowerCase())) confidence=base;
      }
      candidates.push({type,start,end,confidence});
    }
    for(const pat of [rules.secret,rules.pem]) for(const m of s.matchAll(rx(pat))) add('SECRET',m);
    for(const m of s.matchAll(rx(rules.iban,'giu'))){
      const v=m[0].replace(/\s/g,'').toUpperCase(), test=iban(v);
      if(rules.countries[v.slice(0,2)]!==v.length) continue;
      checks.push({kind:'IBAN',start:pos[m.index],...test});
      if(test.remainder===1) add('IBAN',m);
    }
    for(const pat of rules.numbers) for(const m of s.matchAll(rx(pat))){
      const v=m[0].replace(/[\s-]/g,'');
      if(card(v)){
        const test=luhn(v);
        checks.push({kind:'CARD',start:pos[m.index],...test});
        if(test.remainder===0) add('CARD',m);
      }
      if(egypt(v)) add('EG_NID',m,id);
      if(/^[12]\d{9}$/.test(v) && !luhn(v).remainder) add('SA_ID',m,id,'low');
    }
    for(const m of s.matchAll(rx(rules.phone))) add('PHONE',m,phone);
    for(const m of s.matchAll(rx(rules.email))) add('EMAIL',m);
    const used=new Uint8Array(chars.length), findings=[];
    candidates.sort((a,b)=>rules.priority.indexOf(a.type)-rules.priority.indexOf(b.type) ||
      (b.end-b.start)-(a.end-a.start) || a.start-b.start);
    for(const item of candidates){
      if(used.subarray(item.start,item.end).includes(1)) continue;
      used.fill(1,item.start,item.end);
      findings.push(item);
    }
    findings.sort((a,b)=>a.start-b.start);
    const counts={}, identities=new Map(), tokens={}, spans=[];
    let output='', cursor=0, skipped=0;
    for(const {start,end,type,confidence} of findings){
      if(confidence==='low'){skipped++;continue}
      let value=chars.slice(start,end).join('');
      if(type!=='EMAIL' && type!=='SECRET') value=value.replace(/[\s()-]/g,'');
      if(type==='IBAN') value=value.toUpperCase();
      const key=type+':'+value;
      if(!identities.has(key)){
        counts[type]=(counts[type]||0)+1;
        const token='[REDACTED_'+type+'_'+String(counts[type]).padStart(2,'0')+']';
        identities.set(key,token);
        tokens[token]=original.slice(start,end).join('');
      }
      const token=identities.get(key);
      output+=original.slice(cursor,start).join('')+token;
      spans.push({start,end,type,token});
      cursor=end;
    }
    output+=original.slice(cursor).join('');
    return {findings,output,tokens,spans,skipped,checks:checks.sort((a,b)=>a.start-b.start)};
  }
  return {scan};
})();
if (typeof module!=='undefined') module.exports=MaskKeep;