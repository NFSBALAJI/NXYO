#!/usr/bin/env python3
"""
Test script for PDF export functionality
"""

import requests
import json

def test_pdf_export():
    """Test the PDF export endpoint"""
    
    # Test data
    test_data = {
        "question": "What are the key considerations for intellectual property protection in software development?",
        "answer": """
# Intellectual Property Protection in Software Development

## Key Considerations

### 1. Copyright Protection
- **Automatic Protection**: Software code is automatically protected by copyright law
- **Registration**: While not required, registration provides additional legal benefits
- **Duration**: Protection lasts for the life of the author plus 70 years

### 2. Patent Protection
- **Software Patents**: Available for novel, non-obvious, and useful inventions
- **Requirements**: Must meet patentability criteria
- **Process**: Requires formal application and examination

### 3. Trade Secret Protection
- **Confidentiality Agreements**: Essential for protecting proprietary information
- **Security Measures**: Implement technical and administrative safeguards
- **Employee Training**: Regular training on IP protection policies

### 4. Licensing Strategies
- **Open Source**: Consider implications of open source licenses
- **Commercial Licensing**: Develop clear licensing terms
- **Royalty Agreements**: Structure appropriate compensation models

## Best Practices

1. **Document Everything**: Maintain detailed records of development process
2. **Use NDAs**: Require non-disclosure agreements with employees and contractors
3. **Regular Audits**: Conduct periodic IP audits
4. **Legal Consultation**: Work with IP attorneys for complex matters

## Risk Mitigation

- **Infringement Monitoring**: Regularly check for potential infringements
- **Insurance**: Consider IP insurance coverage
- **International Protection**: File for protection in key markets
        """,
        "chartData": {
            "type": "bar",
            "data": {
                "labels": ["Copyright", "Patent", "Trade Secret", "Trademark"],
                "datasets": [{
                    "label": "Protection Level",
                    "data": [85, 60, 75, 70],
                    "backgroundColor": ["#273469", "#2c5aa0", "#4a90e2", "#7bb3f0"]
                }]
            }
        },
        "lawfirmId": 1
    }
    
    try:
        # Test PDF export
        print("Testing PDF export...")
        response = requests.post(
            "http://localhost:8000/api/pdf/export",
            json=test_data,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            print("✅ PDF export successful!")
            print(f"Response size: {len(response.content)} bytes")
            
            # Save the PDF for inspection
            with open("test_export.pdf", "wb") as f:
                f.write(response.content)
            print("📄 PDF saved as 'test_export.pdf'")
            
        else:
            print(f"❌ PDF export failed with status code: {response.status_code}")
            print(f"Error: {response.text}")
            
    except Exception as e:
        print(f"❌ Error testing PDF export: {str(e)}")

def test_pdf_template():
    """Test the PDF template endpoint"""
    
    try:
        print("\nTesting PDF template retrieval...")
        response = requests.get("http://localhost:8000/api/pdf/template/1")
        
        if response.status_code == 200:
            print("✅ PDF template retrieval successful!")
            template_data = response.json()
            print(f"Lawfirm ID: {template_data.get('lawfirm_id')}")
            print(f"Has PDF design: {bool(template_data.get('pdf_design'))}")
            print(f"Has logo: {bool(template_data.get('logo'))}")
            
        else:
            print(f"❌ PDF template retrieval failed with status code: {response.status_code}")
            print(f"Error: {response.text}")
            
    except Exception as e:
        print(f"❌ Error testing PDF template: {str(e)}")

if __name__ == "__main__":
    test_pdf_export()
    test_pdf_template() 