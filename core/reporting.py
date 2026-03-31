# core/reporting.py
import os
from jinja2 import Environment, FileSystemLoader

def generate_html_report(tool_name: str, data: str, output_path: str):
    """
    Generates an HTML report for a given tool and its data.

    Args:
        tool_name: The name of the tool.
        data: The data to be included in the report (as a string).
        output_path: The path to save the generated HTML report.
    """
    try:
        # For now, we will use a simple HTML template string.
        # In the future, we can move this to a separate template file.
        template_str = """
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>FORENSIC X - {{ tool_name }} Report</title>
            <style>
                body {
                    font-family: 'ShareTechMono', monospace;
                    background-color: #0d1b2a;
                    color: #e0e1dd;
                }
                .container {
                    width: 80%;
                    margin: 0 auto;
                    background-color: #1a2b3c;
                    padding: 20px;
                    border: 1px solid #4ea8de;
                }
                h1 {
                    font-family: 'Orbitron', sans-serif;
                    color: #4ea8de;
                    text-align: center;
                }
                pre {
                    background-color: #070e14;
                    padding: 10px;
                    border: 1px solid #134074;
                    white-space: pre-wrap;
                    word-wrap: break-word;
                }
            </style>
        </head>
        <body>
            <div class="container">
                <h1>{{ tool_name }} Report</h1>
                <pre>{{ data }}</pre>
            </div>
        </body>
        </html>
        """
        
        # Using jinja2 to render the template
        from jinja2 import Template
        template = Template(template_str)
        html_content = template.render(tool_name=tool_name, data=data)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
            
        print(f"Report generated successfully at: {output_path}")
        return output_path

    except Exception as e:
        print(f"Error generating report: {e}")
        return None
