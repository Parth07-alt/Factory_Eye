import markdown
from xhtml2pdf import pisa

def md_to_pdf(md_file_path, pdf_file_path):
    with open(md_file_path, 'r', encoding='utf-8') as f:
        md_text = f.read()

    # Convert markdown to HTML
    html_content = markdown.markdown(md_text, extensions=['extra', 'smarty'])

    # Add some basic CSS for a clean PDF look
    styled_html = f"""
    <html>
    <head>
        <style>
            body {{
                font-family: Helvetica, Arial, sans-serif;
                font-size: 14px;
                color: #333333;
                line-height: 1.5;
            }}
            h1 {{ color: #003366; border-bottom: 2px solid #003366; padding-bottom: 5px; }}
            h2 {{ color: #003366; margin-top: 20px; }}
            h3 {{ color: #003366; margin-top: 15px; }}
            hr {{ border: 1px solid #dddddd; }}
            ul, ol {{ margin-bottom: 15px; }}
            li {{ margin-bottom: 5px; }}
        </style>
    </head>
    <body>
        {html_content}
    </body>
    </html>
    """

    # Create the PDF
    with open(pdf_file_path, "w+b") as result_file:
        pisa_status = pisa.CreatePDF(styled_html, dest=result_file)

    if pisa_status.err:
        print("Error generating PDF!")
    else:
        print("PDF Generated Successfully via xhtml2pdf!")

if __name__ == "__main__":
    md_to_pdf("FactoryEye_PRD.md", "FactoryEye_PRD.pdf")
