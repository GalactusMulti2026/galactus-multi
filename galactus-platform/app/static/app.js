let token = localStorage.getItem("qx_token");
const headers = () => ({ "Content-Type":"application/json", ...(token ? {"Authorization":"Bearer "+token}: {}) });
async function api(path, options={}) {
  const r = await fetch(path,{...options,headers:{...headers(),...(options.headers||{})}});
  const data = await r.json().catch(()=>({}));
  if(!r.ok) throw new Error(data.detail || "Request failed");
  return data;
}
async function auth(kind){
  const email=document.getElementById("email").value, password=document.getElementById("password").value;
  try{const d=await api("/api/auth/"+kind,{method:"POST",body:JSON.stringify({email,password})});token=d.access_token;localStorage.setItem("qx_token",token);document.getElementById("authMsg").textContent="Account ready. Activate your monthly subscription to unlock the dashboard.";await refresh();}
  catch(e){document.getElementById("authMsg").textContent=e.message;}
}
async function refresh(){
  if(!token)return;
  try{const me=await api("/api/me");document.getElementById("account").textContent=me.email;document.getElementById("app").classList.remove("hidden");document.getElementById("subStatus").textContent=me.subscription_status;
    if(me.subscription_status==="active"||me.subscription_status==="trialing"){await loadDashboard();}
  }catch(e){localStorage.removeItem("qx_token");token=null;document.getElementById("account").textContent="Not signed in";}
}
async function subscribe(){try{const d=await api("/api/billing/checkout",{method:"POST"});location.href=d.checkout_url;}catch(e){alert(e.message);}}
async function loadDashboard(){
  try{const m=await api("/api/markets");document.getElementById("markets").innerHTML=m.markets.map(x=>`<article class="tile"><small>${x.symbol}</small><strong>${x.change}</strong><small>Activity: ${x.activity} · Signal: ${x.signal}</small></article>`).join("");
  const p=await api("/api/portfolio");document.getElementById("portfolio").textContent=`${p.mode.toUpperCase()} balance: $${p.virtual_balance.toLocaleString()} · ${p.trade_count} trades`;
  const ts=await api("/api/trades");document.getElementById("trades").innerHTML=ts.slice(0,5).map(t=>`<p>${t.side} ${t.quantity} ${t.symbol} · ${t.status}</p>`).join("")||"<p class='muted'>No trades yet.</p>";
  }catch(e){document.getElementById("portfolio").textContent=e.message;}
}
async function trade(){try{const d=await api("/api/trades",{method:"POST",body:JSON.stringify({symbol:document.getElementById("symbol").value,side:document.getElementById("side").value,quantity:Number(document.getElementById("qty").value)})});document.getElementById("tradeMsg").textContent=d.message;await loadDashboard();}catch(e){document.getElementById("tradeMsg").textContent=e.message;}}
refresh();
