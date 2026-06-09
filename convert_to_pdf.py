import os
import sys
import asyncio
from playwright.async_api import async_playwright

async def render_pdf(md_path, pdf_path, title):
    # Read JS libraries
    lib_dir = "c:\\Users\\alcz11702216\\Documents\\GitHub\\PLC_Logger\\_vendor_lib"
    with open(os.path.join(lib_dir, "marked.min.js"), "r", encoding="utf-8") as f:
        marked_js = f.read()
    with open(os.path.join(lib_dir, "mermaid.min.js"), "r", encoding="utf-8") as f:
        mermaid_js = f.read()

    # Read markdown content
    with open(md_path, "r", encoding="utf-8") as f:
        md_content = f.read()

    # Escape </script> tags in markdown content to avoid breaking HTML parser
    md_content_escaped = md_content.replace("</script>", "<\/script>")

    # Prepare HTML template
    html_template = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>{title}</title>
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

        body {{
            font-family: 'Outfit', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            color: #1e293b;
            background-color: #ffffff;
            line-height: 1.6;
            margin: 0;
            padding: 0;
            font-size: 10.5pt;
            -webkit-print-color-adjust: exact;
            print-color-adjust: exact;
        }}

        .markdown-body {{
            padding: 10px;
        }}

        h1, h2, h3, h4, h5, h6 {{
            color: #0f172a;
            font-weight: 700;
            margin-top: 1.8em;
            margin-bottom: 0.6em;
            page-break-after: avoid;
        }}

        h1 {{
            font-size: 24pt;
            border-bottom: 2px solid #e2e8f0;
            padding-bottom: 0.4em;
            margin-top: 0;
        }}

        h2 {{
            font-size: 17pt;
            border-bottom: 1px solid #e2e8f0;
            padding-bottom: 0.3em;
        }}

        h3 {{
            font-size: 13pt;
        }}

        p {{
            margin-top: 0;
            margin-bottom: 1.2em;
        }}

        a {{
            color: #2563eb;
            text-decoration: none;
            font-weight: 500;
        }}

        a:hover {{
            text-decoration: underline;
        }}

        code {{
            font-family: 'JetBrains Mono', monospace;
            font-size: 9pt;
            background-color: #f8fafc;
            padding: 0.2em 0.4em;
            border-radius: 4px;
            border: 1px solid #e2e8f0;
            color: #0f172a;
        }}

        pre {{
            background-color: #f8fafc;
            padding: 1.2em;
            border-radius: 8px;
            border: 1px solid #e2e8f0;
            overflow-x: auto;
            margin: 1.5em 0;
            page-break-inside: avoid;
        }}

        pre code {{
            background-color: transparent;
            padding: 0;
            border: none;
            font-size: 8.5pt;
            color: #334155;
        }}

        .mermaid {{
            display: flex;
            justify-content: center;
            margin: 2em 0;
            page-break-inside: avoid;
            background-color: #f8fafc;
            padding: 1.5em;
            border-radius: 8px;
            border: 1px solid #e2e8f0;
        }}

        .mermaid svg {{
            max-width: 100% !important;
            height: auto !important;
        }}

        table {{
            width: 100%;
            border-collapse: collapse;
            margin: 2em 0;
            page-break-inside: avoid;
        }}

        th, td {{
            border: 1px solid #e2e8f0;
            padding: 10px 14px;
            text-align: left;
        }}

        th {{
            background-color: #f1f5f9;
            font-weight: 600;
            color: #0f172a;
        }}

        tr:nth-child(even) {{
            background-color: #f8fafc;
        }}

        blockquote {{
            margin: 1.8em 0;
            padding: 1.2em 1.6em;
            border-left: 5px solid #cbd5e1;
            background-color: #f8fafc;
            border-radius: 0 8px 8px 0;
            page-break-inside: avoid;
        }}

        blockquote p {{
            margin: 0;
            font-style: normal;
            color: #475569;
        }}

        blockquote.note {{
            border-left-color: #3b82f6;
            background-color: #eff6ff;
        }}
        blockquote.note p {{ color: #1e3a8a; }}

        blockquote.tip {{
            border-left-color: #10b981;
            background-color: #ecfdf5;
        }}
        blockquote.tip p {{ color: #065f46; }}

        blockquote.important {{
            border-left-color: #8b5cf6;
            background-color: #f5f3ff;
        }}
        blockquote.important p {{ color: #5b21b6; }}

        blockquote.warning {{
            border-left-color: #f59e0b;
            background-color: #fffbeb;
        }}
        blockquote.warning p {{ color: #78350f; }}

        blockquote.caution {{
            border-left-color: #ef4444;
            background-color: #fef2f2;
        }}
        blockquote.caution p {{ color: #991b1b; }}

        hr {{
            border: 0;
            height: 1px;
            background: #e2e8f0;
            margin: 2.5em 0;
        }}
    </style>
    <script>
        {marked_js}
    </script>
    <script>
        {mermaid_js}
    </script>
</head>
<body>
    <div id="content" class="markdown-body"></div>
    <script type="text/markdown" id="markdown-source">{md_content_escaped}</script>
    <script>
        async function render() {{
            try {{
                const markdownText = document.getElementById('markdown-source').textContent;
                
                // Parse markdown
                let html = marked.parse(markdownText);
                document.getElementById('content').innerHTML = html;

                // Fix mermaid code blocks
                const mermaidBlocks = document.querySelectorAll('code.language-mermaid');
                mermaidBlocks.forEach(block => {{
                    const pre = block.parentElement;
                    const div = document.createElement('div');
                    div.className = 'mermaid';
                    div.textContent = block.textContent;
                    pre.replaceWith(div);
                }});

                // Convert callouts
                const blockquotes = document.querySelectorAll('blockquote');
                blockquotes.forEach(bq => {{
                    const p = bq.querySelector('p');
                    if (p) {{
                        const text = p.innerHTML;
                        const match = text.match(/^\\\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\\\]/i);
                        if (match) {{
                            const type = match[1].toLowerCase();
                            bq.className = type;
                            p.innerHTML = text.replace(/^\\\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\\\]\\s*/i, '');
                        }}
                    }}
                }});

                // Initialize Mermaid
                mermaid.initialize({{
                    startOnLoad: false,
                    theme: 'neutral',
                    securityLevel: 'loose',
                    flowchart: {{ useMaxWidth: false, htmlLabels: true }}
                }});

                // Run Mermaid rendering
                await mermaid.run();

                // Mark as rendered
                window.mermaidRendered = true;
            }} catch (err) {{
                console.error(err);
                document.body.innerHTML += '<div style="color:red;padding:20px;">Render Error: ' + err.message + '</div>';
                window.mermaidRendered = true;
            }}
        }}
        
        window.addEventListener('load', render);
    </script>
</body>
</html>
"""

    # We will write this HTML to a temporary file, open it in Playwright, and print to PDF.
    temp_html_path = os.path.splitext(pdf_path)[0] + "_temp.html"
    with open(temp_html_path, "w", encoding="utf-8") as f:
        f.write(html_template)

    print(f"Generated temp HTML file at: {temp_html_path}")

    # Start Playwright to print
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page()
        
        # Load local HTML file
        file_url = "file:///" + os.path.abspath(temp_html_path).replace("\\", "/")
        print(f"Opening {file_url} in browser...")
        await page.goto(file_url)
        
        # Wait for mermaid to finish rendering
        print("Waiting for Mermaid rendering to complete...")
        await page.wait_for_function("window.mermaidRendered === true", timeout=30000)
        
        # Give font loading/rendering a tiny bit of extra time
        await asyncio.sleep(1)

        # Print PDF
        print(f"Printing PDF to {pdf_path}...")
        header_html = f'<div style="font-size: 7.5pt; font-family: system-ui, sans-serif; color: #94a3b8; width: 100%; padding-left: 20mm; padding-right: 20mm; display: flex; justify-content: space-between; border-bottom: 1px solid #f1f5f9; padding-bottom: 5px; box-sizing: border-box;"><span>{title}</span><span>PLC Logger System Documentation</span></div>'
        footer_html = '<div style="font-size: 7.5pt; font-family: system-ui, sans-serif; color: #94a3b8; width: 100%; padding-left: 20mm; padding-right: 20mm; display: flex; justify-content: space-between; border-top: 1px solid #f1f5f9; padding-top: 5px; box-sizing: border-box;"><span>System & Deployment Guide</span><span>Page <span class="pageNumber"></span> of <span class="totalPages"></span></span></div>'
        
        await page.pdf(
            path=pdf_path,
            format="A4",
            print_background=True,
            display_header_footer=True,
            header_template=header_html,
            footer_template=footer_html,
            margin={
                "top": "25mm",
                "bottom": "25mm",
                "left": "20mm",
                "right": "20mm"
            }
        )
        print(f"Successfully generated PDF: {pdf_path}")
        await browser.close()

    # Clean up temporary HTML file
    try:
        os.remove(temp_html_path)
        print(f"Removed temp HTML file: {temp_html_path}")
    except Exception as e:
        print(f"Warning: Could not remove temp file {temp_html_path}: {e}")

async def main():
    manuals = [
        ("c:\\Users\\alcz11702216\\Documents\\GitHub\\PLC_Logger\\installation_manual.md", 
         "c:\\Users\\alcz11702216\\Documents\\GitHub\\PLC_Logger\\installation_manual.pdf",
         "PLC Logger Suite — Installation & Deployment Manual"),
        ("c:\\Users\\alcz11702216\\Documents\\GitHub\\PLC_Logger\\crash_and_operational_logging.md",
         "c:\\Users\\alcz11702216\\Documents\\GitHub\\PLC_Logger\\crash_and_operational_logging.pdf",
         "PLC Logger Suite — Crash & Operational Logging Guide"),
        ("c:\\Users\\alcz11702216\\Documents\\GitHub\\PLC_Logger\\analytics_architecture.md",
         "c:\\Users\\alcz11702216\\Documents\\GitHub\\PLC_Logger\\analytics_architecture.pdf",
         "Analytics Viewer — Architecture & Network Analysis")
    ]
    
    for md_path, pdf_path, title in manuals:
        print(f"\nProcessing: {os.path.basename(md_path)}...")
        try:
            await render_pdf(md_path, pdf_path, title)
        except Exception as e:
            print(f"Error rendering {os.path.basename(md_path)}: {e}")

if __name__ == "__main__":
    asyncio.run(main())
