"""
Comprehensive Verification Suite for SSAEE Smart Panel v2 Audit Remediation
Tests security barriers, HTML structure, escaping logic, and file mirror parity.
"""

import os
import re
import xml.etree.ElementTree as ET

def test_removed_files():
    forbidden = [
        'diag.php',
        'promote.php',
        'appbeta.html',
        'includes/bootstrap_backup.php',
        'Gemini code/diag.php',
        'Gemini code/promote.php',
        'Gemini code/appbeta.html',
        'Gemini code/includes/bootstrap_backup.php',
    ]
    for path in forbidden:
        assert not os.path.exists(path), f"Security risk: {path} should not exist!"
    print("[OK] PASS: All temporary, diagnostic, and dead files successfully removed.")

def test_htaccess_rules():
    with open('.htaccess', 'r', encoding='utf-8') as f:
        content = f.read()

    patterns = [
        r'\.zip',
        r'\.tar',
        r'\.gz',
        r'\.bak',
        r'\.backup',
        r'\.sql',
        r'\.env',
        r'\.log',
        r'RewriteRule \^\(includes\|storage\|install\|tests\)/',
        r'X-Content-Type-Options "nosniff"',
        r'Cache-Control "public, max-age=2592000, immutable"',
    ]
    for pat in patterns:
        assert re.search(pat, content), f"Missing security/caching directive in .htaccess: {pat}"
    print("[OK] PASS: .htaccess contains robust security barriers, sensitive file blocks, and caching rules.")

def test_admin_cron_and_filter():
    with open('includes/admin.php', 'r', encoding='utf-8') as f:
        content = f.read()

    # Check cron before admin_require
    cron_pos = content.find("if ($action === 'cron')       { admin_action_cron(); return; }")
    require_pos = content.find("$admin = admin_require();")
    assert cron_pos != -1, "admin_action_cron bypass handler missing"
    assert cron_pos < require_pos, "cron handler must be evaluated BEFORE admin_require()"

    # Check allowedCols whitelist in admin_action_list
    assert "$allowedCols = array_unique(array_merge(" in content, "Missing column whitelist in admin.php"
    assert "in_array($filterCol, $allowedCols, true)" in content, "Missing whitelist membership check"
    assert "`{$filterCol}` = ?" in content, "Missing SQL identifier escaping (backticks) for filter column"
    print("[OK] PASS: Admin cron authentication routing and filter column whitelist are verified.")

def test_site_phone_and_delete_fallback():
    with open('includes/site.php', 'r', encoding='utf-8') as f:
        content = f.read()

    # Phone uniqueness and sync
    assert "OR (? != '' AND Phone = ?)" in content, "Missing phone uniqueness check in site_update_profile"
    assert "UPDATE web_users SET phone = ?, updated_at = NOW() WHERE id = ?" in content, "Missing phone sync to web_users"

    # Account delete DB state fallback
    assert "INSERT INTO bot_user_states (telegram_id, state, data) VALUES (?, 'acct_delete', ?)" in content, "Missing DB state backup for account delete"
    assert "SELECT data FROM bot_user_states WHERE telegram_id = ? AND state = 'acct_delete'" in content, "Missing DB state fallback check in delete confirm"
    assert "DELETE FROM bot_user_states WHERE telegram_id = ? AND state = 'acct_delete'" in content, "Missing DB state cleanup on delete"
    print("[OK] PASS: Profile phone synchronization and account delete fallback are verified.")

def test_js_escaping():
    for js_path in ['assets/app.js', 'admin/assets/admin.js']:
        with open(js_path, 'r', encoding='utf-8') as f:
            code = f.read()

        assert ".replace(/&/g, '&amp;')" in code, f"Missing & escape in {js_path}"
        assert ".replace(/</g, '&lt;')" in code, f"Missing < escape in {js_path}"
        assert ".replace(/>/g, '&gt;')" in code, f"Missing > escape in {js_path}"
        assert '.replace(/"/g, \'&quot;\')' in code, f"Missing \" escape in {js_path}"
        assert ".replace(/'/g, '&#39;')" in code, f"Missing ' escape in {js_path}"
        assert "function safeUrl(url)" in code, f"Missing safeUrl in {js_path}"
    print("[OK] PASS: Full 5-character DOM attribute escaping & safeUrl verified in app.js and admin.js.")

def test_html_validity_and_seo():
    with open('app.html', 'r', encoding='utf-8') as f:
        html = f.read()

    # Viewport WCAG 1.4.4
    assert '<meta name="viewport" content="width=device-width, initial-scale=1.0">' in html, "Viewport must not restrict zoom"
    assert 'user-scalable=no' not in html, "user-scalable=no violates WCAG 1.4.4"

    # SEO tags
    assert '<meta name="description"' in html, "Missing meta description"
    assert '<meta property="og:title"' in html, "Missing og:title"
    assert '<meta property="og:description"' in html, "Missing og:description"

    # Telegram non-blocking
    assert ('telegram-web-app.js" defer' in html or 'telegram-web-app.js" async' in html), "Telegram WebApp script must be non-blocking (defer/async)"

    # Mismatched tags & 3D icons
    assert '<span>گروه‌های درسی ترم جاری</span></a>' not in html, "Found broken button tag for classes"
    assert '<span>اسپانسرشیپ' not in html or '<span>اسپانسرشیپ</span></a>' not in html, "Found broken button tag for sponsor"
    assert '<span>گروه‌های درسی ترم جاری</span></button>' in html, "Button tag for classes not properly closed"
    assert '<span>اسپانسرشیپ</span></button>' in html, "Button tag for sponsor not properly closed"
    assert 'assets/icons/3d/' in html, "3D icons missing in app.html"

    print("[OK] PASS: app.html validated for WCAG 1.4.4, SEO meta tags, non-blocking script, and valid HTML tags.")

def test_robots_and_sitemap():
    assert os.path.exists('robots.txt'), "robots.txt missing"
    assert os.path.exists('sitemap.xml'), "sitemap.xml missing"

    with open('robots.txt', 'r', encoding='utf-8') as f:
        robots = f.read()
    assert 'Disallow: /admin/' in robots, "robots.txt must protect admin"
    assert 'Sitemap:' in robots, "robots.txt must point to sitemap"

    # Validate XML syntax
    tree = ET.parse('sitemap.xml')
    root = tree.getroot()
    assert 'urlset' in root.tag, "sitemap.xml root must be urlset"
    urls = [elem.text for elem in root.findall('.//{http://www.sitemaps.org/schemas/sitemap/0.9}loc')]
    assert 'https://ssaee.mhdr-shpr.ir/' in urls, "Root URL missing in sitemap"

    print("[OK] PASS: robots.txt and sitemap.xml verified and well-formed.")

def test_mirror_parity():
    if not os.path.exists('Gemini code'):
        print("[OK] PASS: Standalone repository environment (Gemini code mirror not present).")
        return
    files_to_check = [
        'app.html',
        'error.php',
        'robots.txt',
        'sitemap.xml',
        '.htaccess',
        'assets/app.css',
        'assets/app.js',
        'admin/app.html',
        'admin/assets/admin.css',
        'admin/assets/admin.js',
        'includes/admin.php',
        'includes/bot.php',
        'includes/maintenance.php',
        'includes/site.php',
    ]
    for rel_path in files_to_check:
        root_file = rel_path
        mirror_file = os.path.join('Gemini code', rel_path)
        assert os.path.exists(root_file), f"Missing root file: {root_file}"
        assert os.path.exists(mirror_file), f"Missing mirror file: {mirror_file}"
        with open(root_file, 'rb') as f1, open(mirror_file, 'rb') as f2:
            data1 = f1.read()
            data2 = f2.read()
            assert data1 == data2, f"Byte-for-byte mismatch between {root_file} and {mirror_file}!"
    print(f"[OK] PASS: All {len(files_to_check)} files are 100% byte-for-byte identical with Gemini code/ mirror.")

def test_floating_navbars():
    with open('assets/app.css', 'r', encoding='utf-8') as f:
        app_css = f.read()
    assert 'bottom: calc(14px + env(safe-area-inset-bottom, 0px));' in app_css, 'app.css tabbar floating bottom missing'
    assert 'border-radius: var(--radius);' in app_css, 'app.css tabbar rounded corners missing'

    with open('admin/assets/admin.css', 'r', encoding='utf-8') as f:
        admin_css = f.read()
    assert '.admin-tabbar' in admin_css, 'admin.css tabbar missing'
    assert 'bottom: calc(14px + env(safe-area-inset-bottom, 0px));' in admin_css, 'admin.css tabbar floating bottom missing'

    with open('admin/app.html', 'r', encoding='utf-8') as f:
        admin_html = f.read()
    assert 'id="adminTabbar"' in admin_html, 'admin.html tabbar missing'

    print("[OK] PASS: Floating bottom navbars verified in app and admin.")

def test_v24_updates():
    for f in [
        'assets/vendor/bootstrap-icons/bootstrap-icons.min.css',
        'assets/vendor/bootstrap-icons/fonts/bootstrap-icons.woff2',
        'assets/vendor/bootstrap-icons/fonts/bootstrap-icons.woff',
    ]:
        assert os.path.exists(f) and os.path.getsize(f) > 1000, f"Missing local Bootstrap Icons file: {f}"

    with open('includes/maintenance.php', 'r', encoding='utf-8') as f:
        maint = f.read()
    assert 'maint-overlay' in maint and 'backdrop-filter:blur(22px)' in maint, "Maintenance blur overlay missing"
    assert 'پنل در حال بروزرسانی می‌باشد لطفا بعدا مراجعه نمایید.' in maint, "Maintenance exact text missing"

    with open('includes/admin.php', 'r', encoding='utf-8') as f:
        adm = f.read()
    assert 'function admin_action_dup_users(' in adm, "Duplicate users wizard backend missing"

    with open('admin/assets/admin.js', 'r', encoding='utf-8') as f:
        adm_js = f.read()
    assert 'function renderDupUsersWizard(' in adm_js, "Duplicate users wizard frontend missing"

    print("[OK] PASS: Local Bootstrap Icons, blur maintenance mode, and duplicate users wizard verified.")

def test_v25_updates():
    import json

    # 1. Dual-language certificate engine
    with open('includes/certificates.php', 'r', encoding='utf-8') as f:
        certs = f.read()
    assert 'cert_fa_default_fields(' in certs, 'Missing Persian cert default fields'
    assert 'cert_create_gd_image(' in certs and 'imagecreatefromwebp' in certs, 'Missing WebP-aware GD loader'

    # 2. LinkedIn + Dual-lang + Notifications in site.php & app.js & app.html
    with open('includes/site.php', 'r', encoding='utf-8') as f:
        site = f.read()
    assert "case 'notifications':" in site and "case 'notifications_read':" in site, 'Missing notifications API routes'
    assert 'function site_notifications(' in site and 'function site_notifications_read(' in site, 'Missing notifications handlers'

    with open('assets/app.js', 'r', encoding='utf-8') as f:
        app_js = f.read()
    assert 'function linkedInCertUrl(' in app_js and 'linkedin.com/profile/add' in app_js, 'Missing LinkedIn cert helper'
    assert 'گواهی فارسی' in app_js and 'گواهی انگلیسی' in app_js, 'Missing dual-language cert buttons'
    assert 'function loadNotifications(' in app_js, 'Missing loadNotifications()'
    assert "APP_VERSION = '2.5.122'" in app_js, 'app.js version not bumped to 2.5.122'

    with open('app.html', 'r', encoding='utf-8') as f:
        app_html = f.read()
    assert 'id="notifBtn"' in app_html and 'id="modalNotifications"' in app_html, 'Missing notification bell/modal in app.html'
    assert "rel='manifest' href='manifest.json'" in app_html, 'Missing manifest link in app.html'
    assert 'v2.5.122' in app_html, 'app.html version not bumped to v2.5.122'

    # 3. PWA manifest & service worker
    assert os.path.exists('manifest.json') and os.path.exists('sw.js'), 'Missing manifest.json or sw.js'
    with open('manifest.json', 'r', encoding='utf-8') as f:
        mf = json.load(f)
    assert mf.get('display') == 'standalone' and mf.get('dir') == 'rtl', 'Invalid PWA manifest.json'
    with open('sw.js', 'r', encoding='utf-8') as f:
        sw = f.read()
    assert "url.searchParams.has('api')" in sw and "url.pathname.startsWith('/admin')" in sw, 'sw.js must bypass API and /admin'

    # 4. Admin tickets, WebP converter, alerts, squircle CSS, version 2.5.121
    with open('includes/admin.php', 'r', encoding='utf-8') as f:
        adm = f.read()
    assert 'function admin_convert_to_webp(' in adm, 'Missing WebP converter in admin.php'
    assert 'function admin_action_tickets(' in adm and "case 'tickets':" in adm, 'Missing tickets handler in admin.php'
    for role in ["'tech_admin'", "'superadmin'", "'associations_admin'"]:
        assert role in adm, f'Missing role {role}'

    assert 'function admin_action_alerts(' in adm and "case 'alerts':" in adm, 'Missing live alerts endpoint in admin.php'
    assert 'در حال بررسی' in adm and 'تایید شده' in adm and 'رد شده' in adm, 'Missing updated status labels in admin.php'
    assert 'function admin_section_roles(' in adm, 'Missing admin_section_roles in admin.php'

    with open('admin/assets/admin.js', 'r', encoding='utf-8') as f:
        adm_js = f.read()
    assert 'function renderTicketsSection(' in adm_js, 'Missing tickets UI in admin.js'
    assert 'opts.query' in adm_js and 'ticket-quick-close' in adm_js, 'Missing tickets query support or quick close in admin.js'
    assert 'function syncSidebarAlerts(' in adm_js and 'function refreshLiveAlerts(' in adm_js, 'Missing live sidebar alerts in admin.js'
    assert 'pageRolesBadge' in adm_js, 'Missing pageRolesBadge in admin.js'
    assert "2.5.122" in adm_js, 'admin.js version not bumped to 2.5.122'

    with open('admin/assets/admin.css', 'r', encoding='utf-8') as f:
        adm_css = f.read()
    assert 'corner-shape: squircle;' in adm_css and '.ticket-thread' in adm_css, 'Missing squircle or ticket thread styles in admin.css'

    with open('admin/app.html', 'r', encoding='utf-8') as f:
        adm_html = f.read()
    assert 'id="pageRolesBadge"' in adm_html, 'Missing pageRolesBadge in admin/app.html'
    assert 'v2.5.122' in adm_html, 'admin/app.html version not bumped to v2.5.122'

    # 5. GITHUB Repo parity for v2.5.121 files
    if os.path.exists('GITHUB Repo'):
        for rel in [
            'manifest.json', 'sw.js', 'app.html', 'assets/app.css', 'assets/app.js',
            'admin/app.html', 'admin/assets/admin.css', 'admin/assets/admin.js',
            'includes/certificates.php', 'includes/site.php', 'includes/admin.php',
        ]:
            dst = os.path.join('GITHUB Repo', rel)
            assert os.path.exists(dst), f'Missing in GITHUB Repo: {rel}'
            assert open(rel, 'rb').read() == open(dst, 'rb').read(), f'GITHUB Repo mismatch: {rel}'

    print("[OK] PASS: v2.5.121 features (dual-lang certs, LinkedIn, notifications, tickets, PWA, WebP, squircle, GITHUB Repo parity) verified.")

if __name__ == '__main__':
    print("=" * 60)
    print("PANEL AUDIT VERIFICATION TEST HARNESS")
    print("=" * 60)
    test_removed_files()
    test_htaccess_rules()
    test_admin_cron_and_filter()
    test_site_phone_and_delete_fallback()
    test_js_escaping()
    test_html_validity_and_seo()
    test_robots_and_sitemap()
    test_mirror_parity()
    test_floating_navbars()
    test_v24_updates()
    test_v25_updates()
    print("=" * 60)
    print("ALL VERIFICATION TESTS PASSED SUCCESSFULLY! (100% GREEN)")
    print("=" * 60)
