import { authClient } from "./auth-client.js";

let token = null;
const headers = () => ({ "Content-Type":"application/json", ...(token ? {"Authorization":"Bearer "+token}: {}) });
async function api(path, options={}) {
  const request = () => fetch(path,{...options,headers:{...headers(),...(options.headers||{})}});
  let r = await request();
  if(r.status===401 && token) {
    await setAccessToken();
    r = await request();
  }
  const data = await r.json().catch(()=>({}));
  if(!r.ok) throw new Error(data.detail || "Request failed");
  return data;
}
async function setAccessToken() {
  const result = await authClient.token();
  if (result.error || !result.data?.token) throw new Error(result.error?.message || "Unable to obtain a secure session token");
  token = result.data.token;
}
function showVerification(message) {
  document.getElementById("otp").hidden=false;
  document.getElementById("verifyEmail").hidden=false;
  document.getElementById("authMsg").textContent=message;
}
async function sendVerificationCode() {
  const email=document.getElementById("email").value.trim();
  if(!email) { document.getElementById("authMsg").textContent="Enter your email address first."; return; }
  try {
    const result=await authClient.emailOtp.sendVerificationOtp({email,type:"email-verification"});
    if(result.error) throw new Error(result.error.message || "Unable to send verification code");
    showVerification("A verification code has been sent to your email. Enter it above.");
  } catch(e) { document.getElementById("authMsg").textContent=e.message || "Unable to send verification code"; }
}
async function verifyEmail() {
  const email=document.getElementById("email").value.trim();
  const otp=document.getElementById("otp").value.trim();
  const password=document.getElementById("password").value;
  try {
    const result=await authClient.emailOtp.verifyEmail({email,otp});
    if(result.error) throw new Error(result.error.message || "Email verification failed");
    const session=await authClient.getSession();
    if(!session.data?.user && password) {
      const login=await authClient.signIn.email({email,password});
      if(login.error) throw new Error(login.error.message || "Email verified. Please log in.");
    }
    await setAccessToken();
    document.getElementById("authMsg").textContent="Email verified. You are signed in."; 
    await refresh();
  } catch(e) { document.getElementById("authMsg").textContent=e.message || "Email verification failed"; }
}
async function auth(kind) {
  const email=document.getElementById("email").value.trim();
  const password=document.getElementById("password").value;
  const msg=document.getElementById("authMsg");
  msg.textContent="Please wait…";
  try {
    const result = kind === "register"
      ? await authClient.signUp.email({email,password,name:email.split("@")[0]})
      : await authClient.signIn.email({email,password});
    if (result.error) throw new Error(result.error.message || "Authentication failed");
    if(kind==="register") {
      showVerification("Account created. Check your email for the verification code, then enter it above.");
      return;
    }
    await setAccessToken();
    msg.textContent="Signed in successfully."; 
    await refresh();
  } catch(e) { msg.textContent=e.message || "Unable to sign in"; }
}
async function signOut() {
  try { await authClient.signOut(); } finally {
    token=null;
    document.getElementById("app").classList.add("hidden");
    document.getElementById("account").textContent="Not signed in";
      document.getElementById("signOut").hidden=true;
    document.getElementById("authMsg").textContent="You have signed out.";
  }
}
async function refresh() {
  try {
    const session=await authClient.getSession();
    if(session.error || !session.data?.user) {
      token=null;
      document.getElementById("account").textContent="Not signed in";
      document.getElementById("signOut").hidden=true;
      document.getElementById("app").classList.add("hidden");
      return;
    }
    await setAccessToken();
    const me=await api("/api/me");
    document.getElementById("account").textContent=me.email;
    document.getElementById("signOut").hidden=false;
    document.getElementById("app").classList.remove("hidden");
    document.getElementById("subStatus").textContent=me.subscription_status;
    if(me.subscription_status==="active"||me.subscription_status==="trialing") await loadDashboard();
  } catch(e) {
    token=null;
    document.getElementById("account").textContent="Not signed in";
    document.getElementById("signOut").hidden=true;
    document.getElementById("app").classList.add("hidden");
    document.getElementById("authMsg").textContent=e.message;
  }
}
async function subscribe(){try{const d=await api("/api/billing/checkout",{method:"POST"});location.href=d.checkout_url;}catch(e){alert(e.message);}}
async function loadDashboard(){
  try {
    const m=await api("/api/markets");
    document.getElementById("markets").innerHTML=m.markets.map(x=>`<article class="tile"><small>${x.symbol}</small><strong>${x.change}</strong><small>Activity: ${x.activity} · Signal: ${x.signal}</small></article>`).join("");
    const p=await api("/api/portfolio");
    document.getElementById("portfolio").textContent=`${p.mode.toUpperCase()} balance: $${p.virtual_balance.toLocaleString()} · ${p.trade_count} trades`;
    const ts=await api("/api/trades");
    document.getElementById("trades").innerHTML=ts.slice(0,5).map(t=>`<p>${t.side} ${t.quantity} ${t.symbol} · ${t.status}</p>`).join("")||"<p class='muted'>No trades yet.</p>";
  } catch(e) { document.getElementById("portfolio").textContent=e.message; }
}
async function trade(){try{const d=await api("/api/trades",{method:"POST",body:JSON.stringify({symbol:document.getElementById("symbol").value,side:document.getElementById("side").value,quantity:Number(document.getElementById("qty").value)})});document.getElementById("tradeMsg").textContent=d.message;await loadDashboard();}catch(e){document.getElementById("tradeMsg").textContent=e.message;}}
document.getElementById("registerBtn").addEventListener("click",()=>auth("register"));
document.getElementById("loginBtn").addEventListener("click",()=>auth("login"));
document.getElementById("sendCode").addEventListener("click",sendVerificationCode);
document.getElementById("verifyEmail").addEventListener("click",verifyEmail);
document.getElementById("signOut").addEventListener("click",signOut);
document.getElementById("subscribeBtn").addEventListener("click",subscribe);
document.getElementById("tradeBtn").addEventListener("click",trade);
if ("serviceWorker" in navigator) window.addEventListener("load",()=>navigator.serviceWorker.register("/static/service-worker.js").catch(console.error));
refresh();
