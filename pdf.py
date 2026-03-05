from fpdf import FPDF

def create_pdf(file_name, text_content):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.set_font("Arial", size=12)
    for line in text_content.split('\n'):
        pdf.multi_cell(0, 10, line)
    pdf.output(file_name)

# 1. FAQ PDF
faq_text = """
Q: How do I reset my password?
A: To reset your password, go to the login page, click "Forgot Password", and follow the instructions sent to your email.

Q: How do I update my billing information?
A: Go to your account settings, click "Billing", and then "Update Payment Method".

Q: What is the warranty period for Product X?
A: Product X comes with a 1-year limited warranty starting from the date of purchase.
"""
create_pdf("support_docs/faq.pdf", faq_text)

# 2. Manual PDF
manual_text = """
Product X User Manual:

1. Setup:
   - Unbox the device carefully.
   - Connect it to a power source.
   - Turn it on by pressing the power button for 3 seconds.

2. Troubleshooting:
   - If the device does not turn on, check the power cable.
   - If the device is unresponsive, perform a reset by holding the power button for 10 seconds.

3. Connectivity:
   - Connect to Wi-Fi via Settings > Network.
   - Ensure the firmware is updated to the latest version.
"""
create_pdf("support_docs/manual.pdf", manual_text)

# 3. Tickets PDF
tickets_text = """
Ticket #101:
Issue: User cannot log in.
Solution: Guided user through "Forgot Password" process. Issue resolved.

Ticket #102:
Issue: Device not connecting to Wi-Fi.
Solution: Instructed user to reset router and re-enter network credentials.

Ticket #103:
Issue: Warranty claim for defective Product X.
Solution: Verified purchase date and initiated warranty replacement.
"""
create_pdf("support_docs/tickets.pdf", tickets_text)

print("PDFs created successfully!")