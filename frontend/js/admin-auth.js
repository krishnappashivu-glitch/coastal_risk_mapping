import { acceptInvite, getUser, handleAuthCallback, login, logout, requestPasswordRecovery, updateUser } from '@netlify/identity';

const status = document.getElementById('adminAuthStatus');
const form = document.getElementById('adminLogin');
const email = document.getElementById('adminEmail');
const password = document.getElementById('adminPassword');
const submit = document.getElementById('adminLoginButton');
const recover = document.getElementById('adminRecover');
const signOut = document.getElementById('adminLogout');
let callback;

function setAccess(admin) {
  document.dispatchEvent(new CustomEvent('coastal-admin-access', { detail: { admin } }));
}

async function showSession() {
  const session = await window.apiRequest('/admin/session');
  const passwordSetup = callback?.type === 'invite' || callback?.type === 'recovery';
  setAccess(session.admin && !passwordSetup);
  form.hidden = !passwordSetup && (session.signedIn || session.local);
  signOut.hidden = !session.signedIn || passwordSetup;
  document.getElementById('adminEmailField').hidden = passwordSetup;
  document.getElementById('adminPasswordLabel').textContent = passwordSetup ? 'New password' : 'Password';
  email.required = !passwordSetup;
  password.autocomplete = passwordSetup ? 'new-password' : 'current-password';
  password.minLength = passwordSetup ? 6 : 0;
  recover.hidden = passwordSetup;
  submit.textContent = passwordSetup ? 'Set password' : 'Sign in';
  if (passwordSetup) status.textContent = 'Set a password to continue to the location editor.';
  else if (session.admin) status.textContent = 'You can add and remove coastal monitoring locations.';
  else if (session.signedIn) status.textContent = 'Your account does not have the admin role. Location editing is disabled.';
  else status.textContent = 'Sign in with an administrator account to add or remove locations.';
}

form.addEventListener('submit', async event => {
  event.preventDefault();
  submit.disabled = true;
  try {
    if (callback?.type === 'invite') await acceptInvite(callback.token, password.value);
    else if (callback?.type === 'recovery') await updateUser({ password: password.value });
    else await login(email.value, password.value);
    callback = null;
    await showSession();
  } catch {
    status.textContent = 'Could not sign in or save the password. Check your details or request a new reset link.';
  } finally {
    password.value = '';
    submit.disabled = false;
  }
});

recover.addEventListener('click', async () => {
  if (!email.reportValidity()) return;
  recover.disabled = true;
  try {
    await requestPasswordRecovery(email.value);
    status.textContent = 'If that account exists, a password reset link is on its way.';
  } catch {
    status.textContent = 'Could not request a reset link. Try again shortly.';
  } finally {
    recover.disabled = false;
  }
});

signOut.addEventListener('click', async () => {
  setAccess(false);
  try {
    await logout();
    await showSession();
  } catch {
    status.textContent = 'Could not finish signing out. Reload this page to check your session.';
  }
});

try {
  let invalidLink = false;
  if (!['localhost', '127.0.0.1'].includes(window.location.hostname)) {
    try {
      callback = await handleAuthCallback();
      await getUser();
    } catch {
      invalidLink = true;
    }
  }
  await showSession();
  if (invalidLink) status.textContent = 'This sign-in link could not be used. Request a new link or sign in with your password.';
} catch {
  setAccess(false);
  status.textContent = 'The editor sign-in service is temporarily unavailable.';
}
