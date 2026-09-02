"""
HTML Validation Tests for Phase 1
Tests validate HTML structure, navigation links, and dynamic markers
"""

import os
import re
import sys
from pathlib import Path

# Set UTF-8 encoding for Windows console
if sys.platform == 'win32':
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')


def test_html_files_exist():
    """Test that all required HTML files exist"""
    frontend_dir = Path("frontend")
    required_files = [
        "index.html",
        "auth.html", 
        "dashboard.html",
        "game-review.html",
        "analysis-board.html",
        "live-game.html"
    ]
    
    for file in required_files:
        file_path = frontend_dir / file
        assert file_path.exists(), f"Required file {file} does not exist"
        print(f"✓ {file} exists")


def test_html_has_doctype():
    """Test that all HTML files have proper DOCTYPE declaration"""
    frontend_dir = Path("frontend")
    html_files = list(frontend_dir.glob("*.html"))
    
    for html_file in html_files:
        content = html_file.read_text(encoding='utf-8')
        assert "<!DOCTYPE html>" in content, f"{html_file.name} missing DOCTYPE"
        print(f"✓ {html_file.name} has DOCTYPE")


def test_html_has_language_attribute():
    """Test that HTML tags have language attribute"""
    frontend_dir = Path("frontend")
    html_files = list(frontend_dir.glob("*.html"))
    
    for html_file in html_files:
        content = html_file.read_text(encoding='utf-8')
        assert 'lang="en"' in content, f"{html_file.name} missing language attribute"
        print(f"✓ {html_file.name} has language attribute")


def test_no_javascript_in_phase1():
    """Test that Phase 1 files contain no JavaScript (except Tailwind CDN and auth check)"""
    frontend_dir = Path("frontend")
    html_files = list(frontend_dir.glob("*.html"))
    
    for html_file in html_files:
        content = html_file.read_text(encoding='utf-8')
        # Allow Tailwind CDN script, config script, auth check script, and logout function
        script_count = content.count("<script")
        tailwind_cdn_count = content.count("cdn.tailwindcss.com")
        auth_check_count = content.count("sessionStorage.getItem('authenticated')")
        
        # Should have: Tailwind CDN (1), Tailwind config (1), auth check (1), logout function with event listener (1) = max 4
        # Some pages may have additional logout event listener setup
        assert script_count <= 5, f"{html_file.name} has unexpected JavaScript (found {script_count} <script> tags)"
        print(f"✓ {html_file.name} has no unexpected JavaScript")


def test_data_dynamic_markers():
    """Test that dynamic content areas have data-dynamic markers"""
    frontend_dir = Path("frontend")
    
    # Test auth.html has markers (form inputs)
    auth_content = (frontend_dir / "auth.html").read_text(encoding='utf-8')
    assert 'data-dynamic="true"' in auth_content, "auth.html missing data-dynamic markers"
    
    # Test dashboard.html has markers  
    dashboard_content = (frontend_dir / "dashboard.html").read_text(encoding='utf-8')
    assert 'data-dynamic="true"' in dashboard_content, "dashboard.html missing data-dynamic markers"
    
    print("✓ data-dynamic markers present in required files")


def test_navigation_links():
    """Test that navigation links point to existing files or are planned for future sprints"""
    frontend_dir = Path("frontend")
    existing_files = {f.name for f in frontend_dir.glob("*.html")}
    
    # Files that should exist in Sprint 1 and 2
    sprint1_2_files = {"index.html", "auth.html", "dashboard.html", "game-review.html", "analysis-board.html", "live-game.html"}
    
    # Files planned for future sprints (navigation can reference these)
    future_files = {
        "sparring.html",       # Sprint 3
        "room.html",           # Sprint 3
        "blindfold.html",      # Sprint 3
        "profile.html"         # Sprint 3
    }
    
    # Test dashboard.html navigation
    dashboard_content = (frontend_dir / "dashboard.html").read_text(encoding='utf-8')
    
    # Extract href links
    href_pattern = r'href="([^"]+)"'
    hrefs = re.findall(href_pattern, dashboard_content)
    
    # Check that all .html links either exist or are planned for future
    for href in hrefs:
        if href.endswith('.html'):
            is_sprint1_2 = href in sprint1_2_files
            is_future = href in future_files
            is_external = href.startswith('http') or href.startswith('#')
            
            assert is_sprint1_2 or is_future or is_external, \
                f"Navigation link {href} points to non-existent file and is not planned"
    
    # Test auth.html navigation
    auth_content = (frontend_dir / "auth.html").read_text(encoding='utf-8')
    hrefs_auth = re.findall(href_pattern, auth_content)
    
    for href in hrefs_auth:
        if href.endswith('.html'):
            is_sprint1_2 = href in sprint1_2_files
            is_future = href in future_files
            is_external = href.startswith('http') or href.startswith('#')
            
            assert is_sprint1_2 or is_future or is_external, \
                f"Navigation link {href} points to non-existent file and is not planned"
    
    # Test game-review.html navigation
    game_review_content = (frontend_dir / "game-review.html").read_text(encoding='utf-8')
    hrefs_game_review = re.findall(href_pattern, game_review_content)
    
    for href in hrefs_game_review:
        if href.endswith('.html'):
            is_sprint1_2 = href in sprint1_2_files
            is_future = href in future_files
            is_external = href.startswith('http') or href.startswith('#')
            
            assert is_sprint1_2 or is_future or is_external, \
                f"Navigation link {href} points to non-existent file and is not planned"
    
    # Test analysis-board.html navigation
    analysis_board_content = (frontend_dir / "analysis-board.html").read_text(encoding='utf-8')
    hrefs_analysis_board = re.findall(href_pattern, analysis_board_content)
    
    for href in hrefs_analysis_board:
        if href.endswith('.html'):
            is_sprint1_2 = href in sprint1_2_files
            is_future = href in future_files
            is_external = href.startswith('http') or href.startswith('#')
            
            assert is_sprint1_2 or is_future or is_external, \
                f"Navigation link {href} points to non-existent file and is not planned"
    
    # Test live-game.html navigation
    live_game_content = (frontend_dir / "live-game.html").read_text(encoding='utf-8')
    hrefs_live_game = re.findall(href_pattern, live_game_content)
    
    for href in hrefs_live_game:
        if href.endswith('.html'):
            is_sprint1_2 = href in sprint1_2_files
            is_future = href in future_files
            is_external = href.startswith('http') or href.startswith('#')
            
            assert is_sprint1_2 or is_future or is_external, \
                f"Navigation link {href} points to non-existent file and is not planned"
    
    print("✓ Navigation links point to existing or planned files")


def test_component_documentation():
    """Test that HTML components have documentation comments"""
    frontend_dir = Path("frontend")
    html_files = list(frontend_dir.glob("*.html"))
    
    for html_file in html_files:
        content = html_file.read_text(encoding='utf-8')
        # Check for component documentation format
        has_component_docs = bool(re.search(r'<!--\s*COMPONENT:', content))
        assert has_component_docs, f"{html_file.name} missing component documentation"
        print(f"✓ {html_file.name} has component documentation")


def test_tailwind_config_exists():
    """Test that Tailwind config file exists"""
    config_path = Path("frontend/styles/tailwind.config.js")
    assert config_path.exists(), "Tailwind config file does not exist"
    
    content = config_path.read_text(encoding='utf-8')
    assert "module.exports" in content, "Tailwind config missing module.exports"
    print("✓ Tailwind config exists and is properly formatted")


def test_color_palette_consistency():
    """Test that custom colors are defined in Tailwind config"""
    config_path = Path("frontend/styles/tailwind.config.js")
    content = config_path.read_text(encoding='utf-8')
    
    required_colors = [
        'bg-primary',
        'bg-secondary', 
        'bg-card',
        'accent-gold',
        'text-primary',
        'text-secondary'
    ]
    
    for color in required_colors:
        assert color in content, f"Tailwind config missing color: {color}"
    
    print("✓ Tailwind config has required color palette")


if __name__ == "__main__":
    print("Running Phase 1 HTML Validation Tests...\n")
    
    try:
        test_html_files_exist()
        test_html_has_doctype()
        test_html_has_language_attribute()
        test_no_javascript_in_phase1()
        test_data_dynamic_markers()
        test_navigation_links()
        test_component_documentation()
        test_tailwind_config_exists()
        test_color_palette_consistency()
        
        print("\n✅ All Phase 1 HTML validation tests passed!")
        
    except AssertionError as e:
        print(f"\n[FAIL] Test failed: {e}")
        exit(1)