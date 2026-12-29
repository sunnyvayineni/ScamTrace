"""Hand-written Indian message patterns used to train the model alongside the public UCI set.

Each line is one pattern. fill() creates a few variations of it. Variations of one pattern
always stay together (all in training or all in testing), otherwise the accuracy score would
be flattering and false. These patterns are written for this project, modelled on the scam
types described in public advisories. They are not real people's messages.
"""
import random

SCAM = """
Dear customer your {bank} account will be blocked today. Update your PAN card immediately {bad}
{bank} Alert: your KYC has expired. Your account will be suspended within 24 hours. Click {bad} to update
Dear {bank} user your net banking is blocked due to KYC pending. Call our officer {phone}
Your {bank} debit card is deactivated. To reactivate share card number and OTP with our executive {phone}
{bank}: Your reward points worth Rs {amt} expire today. Redeem now {bad}
Dear customer your electricity power will be disconnected tonight at 9.30 pm because your previous month bill was not updated. Contact electricity officer {phone}
Aapka bijli connection aaj raat kat diya jayega. Turant is number par call kare {phone}
Your gas connection will be cut today due to non payment. Install Gas Bill Update.apk and pay Rs 12 to continue
This is officer from CBI Mumbai. A case of money laundering is registered on your Aadhaar. Join video call immediately or you will be arrested
Your parcel to Taiwan containing drugs has been seized by customs. Call {phone} to avoid arrest. Do not tell anyone
TRAI notice: your mobile number will be disconnected in 2 hours for illegal activity. Press 9 or call {phone}
You are under digital arrest. Stay on video call and transfer Rs {amt} to RBI safe account for verification
Your package could not be delivered due to incomplete address. Update address within 12 hours {bad}
India Post: Your parcel is on hold. Pay redelivery fee Rs 25 at {bad}
Hello, we offer part time job. Work from home and earn Rs {amt} daily. Contact WhatsApp {phone}
Hi I am HR from Amazon. Like YouTube videos and earn {amt} per day. Reply YES to join telegram
Your resume is shortlisted. Pay registration fee Rs {amt} to confirm your job offer letter. Limited seats
Data entry job available, no experience, salary {amt} weekly. Security deposit refundable. Call {phone}
Join our VIP stock trading group. 300% guaranteed profit every month. Click {bad}
Double your money in 7 days with crypto. Minimum investment Rs {amt}. Withdraw any time. DM {phone}
Our expert Professor gives sure shot IPO allotment and multibagger tips. Join WhatsApp group now {bad}
Congratulations! You have won Rs 25 lakh in KBC lottery. To claim send bank details to {phone}
Your mobile number is selected in lucky draw. Prize iPhone. Pay Rs {amt} delivery charge and claim {bad}
Free recharge of Rs 749 for all users on this festival. Claim now {bad} and share with 10 friends
Instant personal loan of Rs 5 lakh approved. No CIBIL no documents. Pay processing fee {amt} now {phone}
Get loan in 5 minutes with only Aadhaar card. Download app {bad}
Sir maine galti se aapke number par Rs {amt} bhej diya hai. Please return kar dijiye UPI {upi}
I sent you Rs {amt} by mistake on Google Pay. Please send back it is for hospital
To receive your refund of Rs {amt} approve the collect request and enter your UPI PIN
I want to buy your sofa on OLX. I am army officer. Scan this QR code to receive payment of {amt}
Your vehicle has a pending traffic challan of Rs {amt}. Download RTO Challan.apk to view and pay
Income tax refund of Rs {amt} approved. Submit your account details at {bad} to receive
PM Kisan yojana ka paisa ruk gaya hai. Aadhaar update karne ke liye link par click kare {bad}
Hi mum this is my new number, my phone is broken. Can you send {amt} urgently, will return tomorrow
Uncle I am in police station, please transfer Rs {amt} quickly, do not tell papa
Hello this is customer care. Install AnyDesk so we can process your refund
Your WhatsApp will expire today. Verify your account by sending the 6 digit code you received
Your SIM will be blocked in 24 hours. Complete eSIM KYC by calling {phone}
Netflix: your payment failed. Update card details now or your account will be closed {bad}
Your Paytm wallet KYC is suspended. Paytm office {phone}
प्रिय ग्राहक आपका {bank} खाता आज बंद हो जाएगा। तुरंत केवाईसी अपडेट करें {bad}
आपकी बिजली आज रात काट दी जाएगी। तुरंत बिजली अधिकारी को कॉल करें {phone}
बधाई हो आपने 25 लाख की लॉटरी जीती है। इनाम पाने के लिए कॉल करें {phone}
घर बैठे रोज {amt} रुपये कमाएं। अभी व्हाट्सएप करें {phone}
आपका पार्सल कस्टम में रुका है। गिरफ्तारी से बचने के लिए शुल्क जमा करें {upi}
Dear consumer your meter update is pending, connection will stop. Pay Rs 10 on {bad}
Wedding invitation card attached. Please install Invitation.apk to see details
Government free laptop yojana for students. Register today {bad} last date
Your {bank} credit card has annual charge {amt}. To cancel call {phone} and tell OTP
Dear sir, your account is used in illegal transaction. Transfer balance to secret supervision account until inquiry
I am agent from insurance ombudsman. Your policy bonus Rs {amt} is ready, deposit GST amount first
Hey dear, are you free? I earn daily from gold trading platform, I can teach you, just invest {amt}
I have your private video. Pay Rs {amt} now or I will send it to all your friends and family
Video call recording viral kar dunga, abhi {amt} bhejo {upi}
Hi this is your director, I am in a conference. Purchase Google Play gift cards and share the codes with me on chat
Sister I need Amazon vouchers for a client gift, buy 4 and send photo of the codes, will pay you back
Upgrade your SIM to 5G. Forward the 20 digit SIM card number by SMS to activate
Your eSIM request is received. Reply with the code you got to finish activation
Oh sorry wrong number, but nice to meet you. I live in Hong Kong and trade gold, maybe we can be friends
Your brother is in police custody for a fight. Send Rs {amt} quickly to close the matter {upi}
Your trading account profit is ready. Pay withdrawal tax {amt} to release the money
Unclaimed insurance maturity amount found in your name. Deposit GST of {amt} to receive it
I am CISF jawan transferred to Assam, selling my Royal Enfield cheap. Send advance {amt} for gate pass
House for rent, owner lives in Dubai. Pay token {amt} online and keys will be couriered
We pay Rs 100 for every Google review. Message our manager {phone}
Selected for airport ground staff job. Pay training and uniform charges {amt}, fully refundable
Your Facebook page will be removed for policy violation. Submit appeal at {bad}
Your FASTag is inactive due to incomplete KYC. Update vehicle details {bad}
Aapka cashback aaya hai. Lene ke liye app khole aur PIN dale
Hum bank ke head office se bol rahe hain, card ka number aur CVV bataiye
Your Aadhaar is misused in a crime. Press 1 to speak with the cyber police officer
Scholarship approved for your child. Enter debit card number and CVV at {bad}
आपका वीडियो वायरल कर दूंगा, अभी पैसे भेजो {upi}
आपके भाई को पुलिस ने पकड़ लिया है, छुड़ाने के लिए {amt} रुपये भेजो {phone}
Our robot trades for you and gives 4% daily income. Thousands joined already. Begin with Rs {amt}
Last week members made 3x profit on IPO. Only few places left in premium circle, message now
Bhai main Karan, dost ke phone se message kar raha hu. Mera phone chori ho gaya, {amt} UPI kar de
It is me, my wallet got stolen and I am using a friend's phone. Please UPI {amt} to this number, will return tonight
You did not repay the loan. We will send edited photos to all people in your phone book
Customs caught a parcel in your name with passports and drugs. Officer will connect you to narcotics department
A box with gold and pounds was sent to you by your friend in London. Customs needs {amt} to clear it
Sir I will take your fridge, my man will collect it. I am sending QR code, scan and money will come to you
Your daughter met with an accident and is in ICU. Send {amt} to the doctor for operation
Loan same day without salary slip. Service charge {amt} before disbursal
Your number will stop in 2 hours, press 9 to talk to TRAI officer
आपका नंबर आज बंद हो जाएगा, अधिकारी से बात करने के लिए 1 दबाएं
आपका एटीएम कार्ड बंद है, चालू करने के लिए नंबर बताएं {phone}
मोबाइल से काम करके रोज {amt} रुपये कमाएं, संपर्क करें {phone}
Hotel rating assignment, 20 minutes a day, payout {amt}. Few seats {bad}
Your old coins and notes can sell for lakhs. Pay registration to list them
Rate our products online and get commission. First task pays Rs 150, prepaid tasks give more
Your profile was shortlisted without interview. Deposit {amt} for laptop and ID card courier
Your pension will stop. Submit life certificate by telling OTP to our staff
Festival gift from government for ration card holders, fill the form {bad}
Spin the wheel and win iPhone for 1 rupee {bad}
Dear merchant your QR machine rent will increase. To stop it, share the code we send
We are calling from the police cyber cell, obscene content was found from your phone. Pay fine to close the file
Your insurance has lapsed, pay {amt} to agent personal UPI {upi} to restart with bonus
Hello dear, I saw your profile. I am a widow in UK and want to donate money through you
Verify your age to keep the account, open {bad}
Your car booking refund failed. Call {phone} and share screen to get it
Dear beneficiary, PM housing amount is released. Send Aadhaar photo and {amt} file charge
Your YouTube channel got a strike. Log in here to keep it {bad}
We noticed a purchase of Rs {amt} on your card. If not you, call {phone} immediately to cancel
Your FD is maturing. For higher interest share customer ID and password with our officer
Click to see who viewed your profile {bad}
Get free 50 GB data on Independence Day, share this link in 5 groups {bad}
Your trading demat will be frozen. Send PAN photo and TPIN to {phone}
I am a senior officer's assistant, sir needs {amt} for an emergency, please send and do not call
You are eligible for credit card limit increase. Share card number expiry and CVV on call {phone}
"""

GENUINE = """
{bank}: Rs {amt} debited from A/c XX{n4} on 12-Dec to SWIGGY. Not you? Call the number on the back of your card
Your a/c XX{n4} is credited with Rs {amt} by NEFT. Available balance Rs 45,230.10 - {bank}
{n6} is your OTP for login to {bank} NetBanking. Do not share it with anyone. Bank never asks for OTP
{n6} is the OTP for transaction of Rs {amt} at AMAZON on your {bank} card. Valid for 10 minutes. Never share OTP
Your {bank} credit card statement is generated. Total due Rs {amt}, minimum due Rs 500. Due date 18 Jan
Reminder: EMI of Rs {amt} will be auto debited on 5th. Please maintain sufficient balance
Your electricity bill of Rs {amt} for December is due on 15 Jan. Pay using the official app or at any billing centre
Your order has been shipped and will arrive by Friday. Track it in the Amazon app
Out for delivery: your Flipkart order will be delivered today by 9 PM. Share the delivery code only when you receive the parcel
Your parcel was delivered at 2:15 pm. Thank you for shopping with us
Your appointment with Dr Mehta is confirmed for tomorrow 11 am at City Clinic
PNR {n6}4321 Train 12951 confirmed. Coach B2 berth 34. Happy journey - IRCTC
Your cab is arriving in 3 minutes. White Swift KA 05 MX {n4}. Start code {n4}
Recharge of Rs 299 successful. Validity 28 days, 1.5 GB per day - Jio
You have used 90% of your daily data quota. Data resets at midnight - Airtel
School will remain closed tomorrow due to heavy rain. Online classes will be held as per timetable
Parent teacher meeting is on Saturday at 10 am. Please carry the diary
Hi, are we still meeting for lunch at 1?
Bhai aaj cricket khelne aa raha hai kya? 5 baje ground pe milte hain
Mummy I reached safely, will call you in the evening
Beta khana kha liya? Ghar kab aaoge
Can you send me the notes from yesterday's lecture please
Happy birthday! Wishing you a wonderful year ahead
The meeting is moved to 4 pm, same link as before. Please bring the report
Your interview is scheduled for Monday 10 am at our Whitefield office. Please bring your resume and ID proof
Thank you for applying. We received your application and will contact you if shortlisted. We never charge any fee
Your leave request for 24 Dec has been approved by your manager
Salary for December has been credited. Payslip is available on the HR portal
Dear parent, the fee for quarter 4 is due by 10 Jan. Pay at the school office or on the school portal
Your insurance policy is renewed. The policy document is sent to your registered email
Your gas cylinder booking is confirmed. Pay the delivery person after delivery
Kal subah 7 baje society me paani nahi aayega, please store water
Sale starts tomorrow! Up to 40% off on winter wear at our store in Forum Mall
Get 20% off on your next order above Rs 499. Use code SAVE20 in the app
Your blood test report is ready. Please collect it from the lab counter
Don't forget to pick up milk and bread on the way home
I'll be late, stuck in traffic near Silk Board
Good morning everyone, the yoga class starts at 6:30 today
Your complaint number {n6} is registered. Our engineer will visit tomorrow between 10 and 12
Your income tax return has been processed. Log in to the e-filing portal to view the details
Voter list revision camp on Sunday at the government school. Carry your voter ID
RBI kehta hai: kisi ko bhi apna OTP ya PIN mat bataye. Jaankar baniye, satark rahiye
Beware of fraud calls. {bank} never asks for your PIN, CVV or OTP. Report fraud on 1930
Please find attached the invoice for November. Let me know if you have questions
Movie tickets booked: Screen 3, seats F7 F8, 6:45 pm show. Show this message at the entry
Your UPI payment of Rs {amt} to Sharma Kirana Store was successful
Received Rs {amt} from Priya on Google Pay
Papa ka operation theek ho gaya, doctor ne kaha kal ghar ja sakte hain
आपके खाते XX{n4} में रु {amt} जमा हुए। उपलब्ध शेष रु 12,430 - {bank}
कल स्कूल सुबह 8 बजे से लगेगा, कृपया समय पर आएं
मम्मी मैं घर पहुंच गया, चिंता मत करना
आपका ओटीपी {n6} है। इसे किसी के साथ साझा न करें
दीपावली की हार्दिक शुभकामनाएं आपको और आपके परिवार को
भाई शाम को क्रिकेट खेलने आओगे क्या
Your passport application is under review. Track status on the Passport Seva portal
Library book return date is 5 Jan. Fine of Rs 2 per day after that
Hey can you transfer my share of dinner, Rs {amt}? No hurry
Thanks for lunch yesterday, it was great seeing you after so long
Project submission deadline extended to Friday. Upload your files on the college portal
We are hiring software engineers in Pune, 2 to 4 years experience. Apply on our careers page
Reminder: your car service is due. Book a slot at your nearest service centre
Your {bank} debit card is expiring next month. A new card will be sent to your registered address
Planned maintenance: no electricity in Sector 12 from 10 am to 2 pm on Sunday
Reminder from Smile Dental: your cleaning is due. Call 080 2345 {n4} to book a time
Hi, this is Ramesh the plumber. I will come tomorrow at 10. My number is {phone}
Your new mobile connection is active. Visit the store for any help with your SIM
Selected candidates will report on Monday with original certificates. There is no fee at any stage
Papa hostel fees {amt} bharni hai, account me daal dena please
Your refund of Rs {amt} for the cancelled order will reach your account in 5 to 7 days
Your FASTag was charged Rs 85 at Hoskote toll plaza. Balance Rs {amt}
We missed you today. Your parcel will be delivered tomorrow between 10 and 1
Your subscription renews on 5 Jan for Rs {amt}. Manage it in the app settings
Doctor available today from 5 pm. For appointment call {phone}
Zoom meeting at 6 pm. Meeting ID 812 3456 {n4}, passcode {n4}
Rent {amt} sent, please confirm when you receive it
SIP of Rs {amt} processed. Units will show in your folio tomorrow
Congratulations, you passed the exam with distinction. Collect your certificate from the office
New login to your {bank} app from Pune at 10:15. If this was not you, call the number on your card
Mobile number {phone} is mine, please add me to the family group
आपकी ट्रेन समय पर है। प्लेटफॉर्म नंबर 4
बिजली का बिल {amt} रुपये है, 15 तारीख तक भर देना
{bank}: Rs {amt} spent on card x{n4} at BIGBASKET on 20-Dec. Not you? Call 1800 258 6161
{bank}: Rs {amt} paid from your card x{n4} to Netflix on 27-Dec. See the app for details
Rs {amt} withdrawn at ATM on 14-Dec from A/c X{n4}. If not done by you, call 1800 1234
Your account statement for November has been sent to your registered email - {bank}
Your cheque book request is accepted. It will be sent to your registered address in 5 working days
Interest of Rs 412 credited to your savings account X{n4} - {bank}
Shipment {n6} has been delivered to the security desk at 13:40. Rate us on https://www.bluedart.com
Your order has been delivered. Tell us how it went: https://www.amazon.in/feedback
Your parcel is on the way with Delhivery. Track: https://www.delhivery.com/track/{n6}
Your package arrives tomorrow. Track on https://www.flipkart.com/orders
We could not deliver today as the door was locked. Next attempt tomorrow
Your ITR is processed. See the order at https://www.incometax.gov.in
Police verification is complete for your passport application
Your passport is dispatched by Speed Post. Track on the India Post website
Your trip receipt: Rs {amt}. Thanks for riding with us. Invoice is in your email
Booking confirmed at Hotel Sunrise, 24 to 26 Dec, 2 guests. Pay at the hotel
Your water bill of Rs {amt} is generated. Due 20 Jan. Pay at the ward office or on the official site
Your flight 6E {n4} is on time. Web check-in is open on the airline app
Vaccination reminder: next dose is due on Monday at the health centre
Your prescription is ready at the pharmacy counter
Your driving licence has been printed and sent by post - RTO
Admit card for the exam can be downloaded from the official portal from 3 Jan
Society maintenance of Rs {amt} is due before the 10th. Pay to the society account
Your internet will be upgraded tonight from 1 to 3 am, service may stop for a few minutes
Your warranty registration is complete. Keep this message for service
Bank branch will be closed on Saturday for renovation. Nearest branch is on Station Road
Your car insurance expires on 9 Jan. Renew with your agent or on the insurer website
Your PF contribution of Rs {amt} for December is received - EPFO
Aadhaar authentication was successful at Jio store on 12-Dec. - UIDAI
Your data pack is over. Buy a new pack in the app
Table booked for 4 at 8 pm tonight. See you soon
Biggest sale of the year ends Sunday. Shop now https://www.myntra.com/sale
New course starts Monday. Fee {amt}, first class is free to attend
College fest registrations are open. Entry fee Rs 100 at the gate
Your vehicle service is complete. Bill Rs {amt}. Please collect before 7 pm
Our team will visit on Thursday to check your documents for the loan application
Your round 1 interview is cleared. Round 2 is on Teams on Wednesday
Yaar 500 bhej de lunch ka, kal ka hisaab
Doctor ki fees {amt} de dena, ghar aakar deti hu
I changed my number, old one will stop from Monday
The fridge is still available. Come and see it on Sunday, price {amt}
Photos from the trip are in the shared album, add yours too
Can you get bread and eggs, I will pay you at home
Please pay the milk bill of {amt}, he is at the door
आपका पार्सल कल मिलेगा, धन्यवाद
आपका आधार अपडेट हो गया है। नया कार्ड डाक से आएगा
आज शाम को बाजार चलोगे क्या
राशन 5 से 12 तारीख तक दुकान पर मिलेगा, कार्ड साथ लाएं
गैस सिलेंडर मिल गया है, पैसे दे दिए
डॉक्टर ने दवा बदल दी है, शाम को ले आना
Kindly update the tracker before the standup, thanks
"""

BANKS = ["SBI", "HDFC Bank", "ICICI Bank", "Axis Bank", "PNB", "Kotak"]
BAD = ["http://sbi-kyc.example.xyz/u", "https://bit.ly/3xExample", "http://update-now.example.top", "www.reward-claim.example.click", "https://help-desk.example.online/login"]


def fill(pattern: str, rng: random.Random) -> str:
    return pattern.format(
        bank=rng.choice(BANKS), bad=rng.choice(BAD), phone="9" + "".join(rng.choices("0123456789", k=9)),
        upi=f"help{rng.randint(10, 99)}@ybl", amt=rng.choice(["500", "1,250", "2,000", "4,999", "8500", "15,000", "49,000"]),
        n4=rng.randint(1000, 9999), n6=rng.randint(100000, 999999))


def rows(copies: int = 5, seed: int = 7) -> list[tuple[str, int, str]]:
    """(message, 1 if scam, pattern id)"""
    rng = random.Random(seed)
    result = []
    for label, block in ((1, SCAM), (0, GENUINE)):
        for i, line in enumerate(block.strip().splitlines()):
            seen = {fill(line, rng) for _ in range(copies)}
            result += [(message, label, f"india-{label}-{i}") for message in sorted(seen)]
    return result
