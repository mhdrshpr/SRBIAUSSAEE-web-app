<?php
/* ============================================================
   Maintenance / Upgrade mode
   - Full-page blur overlay over the panel with no close button
   - Displays: «پنل در حال بروزرسانی می‌باشد لطفا بعدا مراجعه نمایید.»
   - Locks all backend APIs except critical whitelist
   - Only tech_admin bypasses the gate and can log in during maintenance
   ============================================================ */

/* ---------------- state ---------------- */

function maintenance_is_active(): bool
{
    static $cache = null;
    if ($cache === null) {
        $cache = setting('maintenance_mode', '0') === '1';
    }
    return $cache;
}

function maintenance_message(): string
{
    return (string)setting('maintenance_message', 'پنل در حال بروزرسانی می‌باشد لطفا بعدا مراجعه نمایید.');
}

/** Only tech_admin bypasses the gate during maintenance mode. */
function maintenance_bypassed(): bool
{
    if (empty($_SESSION['admin']['id'])) {
        return false;
    }
    $uid = (int)$_SESSION['admin']['id'];
    try {
        $hasRole = db_val("SELECT 1 FROM user_roles WHERE user_id = ? AND role = 'tech_admin' LIMIT 1", [$uid]);
        if ($hasRole) return true;
        $legacyRole = (string)(db_val("SELECT role FROM users WHERE id = ? AND is_active = 1 LIMIT 1", [$uid]) ?? '');
        if ($legacyRole === 'tech_admin') return true;
    } catch (Throwable $ex) {
        if (($_SESSION['admin']['role'] ?? '') === 'tech_admin') return true;
    }
    return false;
}

/** API actions that stay reachable during maintenance. */
function maintenance_api_whitelist(): array
{
    return ['ping', 'bot', 'bot_selftest', 'maintenance_check'];
}

function maintenance_api_blocked(string $action): bool
{
    return !in_array($action, maintenance_api_whitelist(), true);
}

/* ---------------- 503 JSON for blocked API calls ---------------- */

function maintenance_json_refuse(): void
{
    http_response_code(503);
    header('Content-Type: application/json; charset=utf-8');
    header('Retry-After: 60');
    echo json_encode(
        ['status' => 'error', 'err' => 1030, 'message' => 'پنل در حال بروزرسانی می‌باشد لطفا بعدا مراجعه نمایید.'],
        JSON_UNESCAPED_UNICODE
    );
    exit;
}

/* ---------------- the maintenance page ---------------- */

function maintenance_render_page(): void
{
    http_response_code(503);
    header('Content-Type: text/html; charset=utf-8');
    header('Retry-After: 60');
    header("Content-Security-Policy: frame-ancestors 'self' https://web.telegram.org https://*.telegram.org;");
    header('X-Content-Type-Options: nosniff');

    $msg = trim(maintenance_message());
    if ($msg === '' || $msg === 'سایت در حال بروزرسانی است.') {
        $msg = 'پنل در حال بروزرسانی می‌باشد لطفا بعدا مراجعه نمایید.';
    }
    $msgHtml = htmlspecialchars($msg, ENT_QUOTES, 'UTF-8');

    $bgBody = '';
    $appHtmlPath = dirname(__DIR__) . '/app.html';
    if (is_file($appHtmlPath)) {
        $raw = (string)@file_get_contents($appHtmlPath);
        if (preg_match('/<body[^>]*>(.*)<\/body>/is', $raw, $m)) {
            $bgBody = preg_replace('/<script\b[^>]*>.*?<\/script>/is', '', $m[1]);
            $bgBody = preg_replace('/\bid="splash"[^>]*>/', 'id="splash" style="display:none">', $bgBody);
        }
    }

    echo '<!DOCTYPE html><html lang="fa" dir="rtl"><head>';
    echo '<meta charset="UTF-8">';
    echo '<meta name="viewport" content="width=device-width,initial-scale=1.0">';
    echo '<meta name="robots" content="noindex,nofollow">';
    echo '<title>بروزرسانی سامانه | انجمن علمی مهندسی برق علوم و تحقیقات</title>';
    echo '<link rel="icon" type="image/svg+xml" href="assets/favicon.svg">';
    echo '<link rel="shortcut icon" href="assets/favicon.ico">';
    echo '<link rel="stylesheet" href="assets/vendor/bootstrap-icons/bootstrap-icons.min.css?v=1132">';
    echo '<link rel="stylesheet" href="assets/app.css?v=24120">';
    echo '<style>
html, body { overflow:hidden !important; height:100% !important; margin:0; padding:0 !important; }
.maint-bg-shell {
  position:fixed; inset:0; overflow:hidden; pointer-events:none !important; user-select:none !important;
  filter:blur(16px) saturate(.75) brightness(.7); transform:scale(1.03);
}
.maint-overlay {
  position:fixed; inset:0; z-index:999999; display:flex; align-items:center; justify-content:center; padding:20px;
  background:rgba(10,10,14,.58); backdrop-filter:blur(22px); -webkit-backdrop-filter:blur(22px);
}
.maint-card {
  position:relative; text-align:center; max-width:440px; width:100%;
  background:rgba(20,20,24,.9); border:1px solid rgba(255,204,0,.28);
  border-radius:26px; padding:40px 28px 32px;
  box-shadow:0 24px 60px rgba(0,0,0,.65);
  animation:mIn .45s cubic-bezier(.2,.8,.3,1);
}
@supports (corner-shape: squircle) {
  .maint-card { corner-shape: squircle; border-radius:36px; }
}
@keyframes mIn { from { opacity:0; transform:translateY(16px) scale(.97); } to { opacity:1; transform:none; } }
.maint-icon {
  width:68px; height:68px; margin:0 auto 16px; border-radius:22px;
  background:rgba(255,204,0,.14); border:1px solid rgba(255,204,0,.35);
  color:#ffcc00; display:grid; place-items:center; font-size:2rem;
}
.maint-icon i { animation:mSpin 8s linear infinite; }
@keyframes mSpin { to { transform:rotate(360deg); } }
.maint-card h1 { font-size:1.15rem; color:#ffcc00; margin:0 0 12px; line-height:1.7; }
.maint-msg { color:#e2e2e8; font-size:.92rem; line-height:2.1; margin:0 0 22px; word-break:break-word; }
.maint-status {
  display:inline-flex; align-items:center; justify-content:center; gap:8px; font-size:.76rem; color:#9d9da6;
  background:rgba(255,255,255,.04); border:1px solid rgba(255,255,255,.1); border-radius:999px; padding:8px 16px;
}
.maint-dot { width:8px; height:8px; border-radius:50%; background:#ffcc00; animation:mBlink 1.2s ease-in-out infinite; }
@keyframes mBlink { 0%,100% { opacity:1; } 50% { opacity:.25; } }
.maint-brand { margin-top:22px; font-size:.74rem; color:#8b8b90; }
@media (prefers-reduced-motion: reduce) { .maint-icon i,.maint-dot { animation:none !important; } }
</style></head><body>';
    echo '<div class="maint-bg-shell" aria-hidden="true">' . $bgBody . '</div>';
    echo '<div class="maint-overlay" role="dialog" aria-modal="true" aria-labelledby="maintTitle">';
    echo '  <main class="maint-card">';
    echo '    <div class="maint-icon"><i class="bi bi-gear-wide-connected"></i></div>';
    echo '    <h1 id="maintTitle">بروزرسانی سامانه</h1>';
    echo '    <p class="maint-msg">' . $msgHtml . '</p>';
    echo '    <div class="maint-status"><span class="maint-dot"></span> بررسی خودکار وضعیت هر ۲۰ ثانیه</div>';
    echo '    <div class="maint-brand">انجمن علمی مهندسی برق علوم و تحقیقات</div>';
    echo '  </main>';
    echo '</div>';
    echo '<script>
(function poll(){
  setTimeout(function(){
    fetch("index.php?api=maintenance_check", {cache:"no-store"})
      .then(function(r){ return r.json(); })
      .then(function(j){
        var on = j && j.data && Number(j.data.maintenance) === 1;
        if (!on) { location.reload(); return; }
        poll();
      })
      .catch(function(){ poll(); });
  }, 20000);
})();
</script>';
    echo '</body></html>';
    exit;
}

/* ---------------- gate (single entry point) ---------------- */

function maintenance_gate(): void
{
    try {
        if (!maintenance_is_active()) return;
        if (maintenance_bypassed()) return;

        if (isset($_GET['api'])) {
            if (!maintenance_api_blocked((string)$_GET['api'])) return;
            maintenance_json_refuse();
        }

        maintenance_render_page();
    } catch (Throwable $ex) {
        error_log('[maintenance] ' . $ex->getMessage());
    }
}

/** Small floating bar for tech_admin viewing the site while maintenance is on. */
function maintenance_admin_bar(): string
{
    try {
        if (!maintenance_is_active() || !maintenance_bypassed()) return '';
    } catch (Throwable $ex) {
        return '';
    }
    $js = '(function(){var b=document.createElement("div");'
        . 'b.style.cssText="position:fixed;bottom:14px;left:50%;transform:translateX(-50%);z-index:99999;'
        . 'background:#1a1a1d;border:1px solid #ffa726;color:#f2f2f3;font-family:YekanBakh,Tahoma,sans-serif;font-size:12px;'
        . 'padding:10px 16px;border-radius:14px;display:flex;gap:10px;align-items:center;box-shadow:0 8px 24px rgba(0,0,0,.5)";'
        . 'b.innerHTML="<span style=\\"color:#ffa726\\">●</span> حالت تعمیر فعال است (فقط ادمین فنی می‌بیند) '
        . '<a href=\\"/admin/\\" style=\\"color:#ffcc00;text-decoration:none\\">پنل مدیریت</a>";'
        . 'document.body.appendChild(b);})();';
    return '<script>' . $js . '</script>';
}
