"""The warning signs. Each one is a plain statement a person can check for themselves.

weight = how much this sign alone should worry you, from 0 to 1. Signs are combined in
analyzer.py. To teach ScamTrace a new trick, add a Signal here and a test for it.
"""
import json
import re
from dataclasses import dataclass, replace
from pathlib import Path

CATEGORIES = {
    "bank": ("Fake bank or KYC message", "नकली बैंक या KYC संदेश"),
    "bill": ("Fake bill or disconnection threat", "नकली बिल या कनेक्शन काटने की धमकी"),
    "police": ("Fake police or 'digital arrest'", "नकली पुलिस या 'डिजिटल अरेस्ट'"),
    "parcel": ("Fake parcel or courier", "नकली पार्सल या कूरियर"),
    "job": ("Fake job or online task", "नकली नौकरी या ऑनलाइन टास्क"),
    "investment": ("Fake investment or trading tips", "नकली निवेश या ट्रेडिंग टिप्स"),
    "prize": ("Fake prize, reward or lottery", "नकली इनाम या लॉटरी"),
    "loan": ("Loan trap", "लोन का जाल"),
    "payment": ("Refund or UPI payment trick", "रिफंड या UPI भुगतान का झांसा"),
    "government": ("Fake challan, subsidy or government notice", "नकली चालान, सब्सिडी या सरकारी नोटिस"),
    "family": ("Pretending to be someone you know", "जान-पहचान वाला बनकर धोखा"),
    "other": ("Other suspicious message", "अन्य संदिग्ध संदेश"),
}


# Used only to name the type of scam when the signs themselves do not make it clear.
CATEGORY_HINTS: tuple[tuple[str, str], ...] = (
    ("job", r"\b(?:job|salary|work from home|hiring|interview|resume|vacancy|joining)\b|नौकरी"),
    ("loan", r"\b(?:loan|emi|cibil)\b|लोन"),
    ("parcel", r"\b(?:parcel|package|courier|fedex|dhl|india ?post|blue ?dart|delivery)\b|पार्सल"),
    ("bill", r"\b(?:electricity|bijli|power|gas|water bill|broadband|meter)\b|बिजली"),
    ("government", r"\b(?:challan|yojana|subsidy|income tax|parivahan|rto|passport|epfo)\b|योजना|चालान"),
    ("investment", r"\b(?:invest\w*|trading|stocks?|crypto|ipo|profit)\b|निवेश"),
    ("prize", r"\b(?:lottery|prize|kbc|gift|reward)\b|लॉटरी|इनाम"),
    ("payment", r"\b(?:refund|cashback|upi|qr|gpay|google pay|phonepe)\b|रिफंड"),
    ("bank", r"\b(?:bank|kyc|account|a/c|card|sbi|hdfc|icici|axis|pnb|kotak|paytm|otp|pan)\b|खाता|बैंक|केवाईसी"),
)


@dataclass(frozen=True)
class Signal:
    id: str
    weight: float
    category: str | None
    patterns: tuple[re.Pattern, ...]
    title: tuple[str, str]
    why: tuple[str, str]
    skip_if_negated: bool = False   # "do NOT share your OTP" is good advice, not a trick


def _p(*patterns: str) -> tuple[re.Pattern, ...]:
    return tuple(re.compile(p, re.I) for p in patterns)


NEGATION = re.compile(r"(?:\bnever\b|\bdo\s*n[o']?t\b|\bdont\b|\bnot\s+(?:to\s+)?|\bno one\b|\bavoid\b|\bwithout\b|\bwon't\b|\bnever asks?\b|\bmat\b|\bna\b|(?<!\S)(?:मत|कभी|न|ना)(?!\S))[^.!?\n]{0,40}$", re.I)
NEGATION_AFTER = re.compile(r"^[^.!?\n]{0,25}?(?:\bmat\b|\bna karen?\b|\bnahi\b|न करें|ना करें|(?<!\S)मत(?!\S)|नहीं)", re.I)

SECRET = r"(?:otp|o\.t\.p|one[ -]?time (?:password|code)|verification code|(?:atm|upi|mpin|m-?pin)?\s*pin\b|cvv|password|passcode|card (?:number|details)|net ?banking details|ओटीपी|पिन)"
BANKISH = r"(?:bank|a/?c|account|acct|debit card|credit card|net ?banking|yono|upi|wallet|khata|खाता|खाते|बैंक|कार्ड)"

SIGNALS: tuple[Signal, ...] = (
    Signal("asks_secret", 0.72, "bank", _p(
        rf"\b(?:share|send|tell|give|provide|forward|submit|enter|confirm|reply with|batao|bataye|bata|bhej\w*)\b[^.!?\n]{{0,45}}{SECRET}",
        rf"{SECRET}[^.!?\n]{{0,30}}\b(?:batao|bataye|bataiye|bata ?do|bhejo|bheje|bhejiye|bhej ?do|share kare?n?|forward it|send it|to me)\b",
        r"\b(?:tell|send|share|read|give|forward|reply with)\b[^.!?\n]{0,30}\b(?:code|(?:\d|four|six|three|sixteen|twenty)[ -]?digit)\b[^.!?\n]{0,40}\b(?:you (?:got|get|receive\w*)|received|number|sms|card|sim)\b",
        r"\b(?:tell|send|give)\b (?:us|me|our \w+)[^.!?\n]{0,15}\bcode\b",
        r"\b(?:card|atm)\b[^.!?\n]{0,40}\b(?:number|teen number|cvv)\b[^.!?\n]{0,15}\b(?:batao|bata\w*|bhej\w*)\b",
        r"(?:ओटीपी|पिन|पासवर्ड)[^।\n]{0,25}(?:बताएं|बताइए|बताओ|भेजें|भेजो|साझा करें|शेयर करें)"),
        ("Asks for a secret code", "गुप्त कोड मांगता है"),
        ("No bank, company or officer ever needs your OTP, PIN, CVV or password. Whoever has it can take your money.",
         "कोई भी बैंक, कंपनी या अधिकारी आपका OTP, PIN, CVV या पासवर्ड नहीं मांगता। जिसके पास यह है, वह आपके पैसे निकाल सकता है।"), True),
    Signal("receive_money_pin", 0.85, "payment", _p(
        r"\b(?:enter|put|use|type|daal\w*)\b[^.!?\n]{0,30}\bpin\b[^.!?\n]{0,40}\b(?:receive|get|accept|credit|collect|claim|refund)",
        r"\b(?:scan|approve|accept)\b[^.!?\n]{0,40}\b(?:qr|request|collect)\b[^.!?\n]{0,40}\b(?:receive|get|credit|refund|claim|cashback|money)",
        r"\b(?:cashback|refund|paisa|paise|amount|payment)\b[^!?\n]{0,80}\b(?:upi )?pin\b[^!?\n]{0,12}\b(?:dal\w*|daal\w*|enter|lagao|lagaye\w*)\b",
        r"\b(?:receive|get|claim)\b[^.!?\n]{0,40}\b(?:scan|enter (?:your )?(?:upi )?pin|approve (?:the )?(?:collect |payment )?request)"),
        ("Says you need a PIN or QR code to receive money", "पैसे पाने के लिए PIN या QR कोड मांगता है"),
        ("You never enter a PIN or scan a code to receive money. Doing so sends your money out.",
         "पैसे पाने के लिए कभी PIN डालने या QR स्कैन करने की ज़रूरत नहीं होती। ऐसा करने से आपके पैसे कट जाते हैं।"), True),
    Signal("recovery_offer", 0.72, "payment", _p(
        r"\b(?:recover\w*|get back|refund)\b[^\n]{0,60}\b(?:lost|scammed|fraud|cheated|stolen)\b[^\n]{0,80}\b(?:fees?|charges?|pay|deposit|contact|expert|team|guarantee\w*)\b"),
        ("Offers to recover money you lost", "खोया पैसा वापस दिलाने का दावा करता है"),
        ("People who lost money are targeted again with this promise. Only the police and your bank can help, and 1930 is free.",
         "ठगे गए लोगों को इसी वादे से दोबारा ठगा जाता है। मदद सिर्फ पुलिस और बैंक कर सकते हैं, और 1930 मुफ्त है।"), True),
    Signal("chain_gift", 0.6, "prize", _p(
        r"\b(?:anniversary|celebration|years?)\b[^\n]{0,90}\b(?:answer|questions?|every (?:family|user|one)|free|gift|win)\b[^\n]{0,60}",
        r"\b(?:share|send|forward)\b[^.!?\n]{0,40}\b(?:\d+|ten|five)\s+(?:friends|groups|people|contacts)\b", r"\d+ (?:लोगों|दोस्तों|ग्रुप)[^।\n]{0,20}(?:भेज|शेयर)"),
        ("Promises a gift for a quiz or for sharing", "क्विज़ या शेयर करने पर इनाम का लालच"),
        ("These pages collect your details and use you to reach your friends. Companies announce offers on their own website.",
         "ऐसे पेज आपकी जानकारी लेते हैं और आपके दोस्तों तक पहुंचते हैं। कंपनियां ऑफर अपनी वेबसाइट पर बताती हैं।")),
    Signal("sim_takeover", 0.72, "bank", _p(
        r"\b(?:20|twenty)[ -]?digit\b[^.!?\n]{0,40}\bsim\b", r"\bsim\b[^.!?\n]{0,60}\b(?:20|twenty)[ -]?digit\b",
        r"\b(?:e-?sim|sim (?:swap|upgrade)|4g to 5g|5g upgrade)\b[^.!?\n]{0,70}\b(?:sms|forward|reply|send|code|email)\b"),
        ("Tries to move your SIM to another phone", "आपका SIM दूसरे फोन पर चालू कराने की कोशिश"),
        ("With your SIM number, a scammer can receive your calls and OTPs. Change a SIM only at the operator's store.",
         "SIM नंबर मिलने पर ठग आपके कॉल और OTP पा सकता है। SIM केवल कंपनी के स्टोर पर बदलवाएं।"), True),
    Signal("blackmail", 0.88, "police", _p(
        r"\b(?:recorded|video|photos?|pictures?|nudes?|webcam|screenshots?)\b[^\n]{0,120}\b(?:your|all) (?:contacts?|friends|family|relatives|followers)\b",
        r"\b(?:send|pay|transfer)\b[^\n]{0,60}\b(?:or|otherwise|else|warna|nahi to)\b[^\n]{0,60}\b(?:video|photos?|viral|leak\w*|expose\w*|post it)\b",
        r"\bviral\b[^.!?\n]{0,40}\b(?:kar|video|photo|unless|pay)\b", r"(?:वीडियो|फोटो)[^।\n]{0,40}वायरल"),
        ("Threatens to share private photos or videos", "निजी फोटो या वीडियो फैलाने की धमकी"),
        ("Do not pay: paying leads to more demands. Keep the messages as proof, tell someone you trust and report to 1930.",
         "पैसे न दें, देने पर मांग बढ़ती जाती है। संदेश सबूत के लिए रखें, किसी भरोसेमंद को बताएं और 1930 पर शिकायत करें।"), True),
    Signal("gift_cards", 0.75, "family", _p(
        r"\b(?:buy|purchase|get|arrange|need)\b[^.!?\n]{0,40}\b(?:gift ?cards?|vouchers?|google play cards?|steam cards?)\b[^\n]{0,80}\b(?:send|share|codes?|pictures?|scratch|whatsapp)\b"),
        ("Asks you to buy gift cards and send the codes", "गिफ्ट कार्ड खरीदकर कोड भेजने को कहता है"),
        ("No boss, relative or office pays with gift card codes. Phone the person on their usual number.",
         "कोई बॉस, रिश्तेदार या दफ्तर गिफ्ट कार्ड कोड से भुगतान नहीं करता। उनके पुराने नंबर पर फोन करें।")),
    Signal("pay_to_release", 0.68, None, _p(
        r"\b(?:pay|deposit|send|transfer|submit)\b[^.!?\n]{0,45}\b(?:tax|charges?|fees?|gst|insurance|commission|percent|token|\d+\s?%)[^.!?\n]{0,45}\b(?:to|for|before)\b[^.!?\n]{0,20}\b(?:release|withdraw\w*|unlock|disburs\w*|claim|get|receive|credit)\b",
        r"\b(?:unlock(?:ing)?|withdrawal|release|clearance)\s+(?:tax|fees?|charges?)\b",
        r"\b(?:bonus|unclaimed|maturity|inheritance|insurance claim|policy)\b[^\n]{0,90}\b(?:deposit|pay)\b[^.!?\n]{0,40}(?:\d|tax|gst|fee)"),
        ("Asks you to pay to release your own money", "आपका ही पैसा देने के लिए पहले पैसे मांगता है"),
        ("Real taxes and charges are deducted from the amount. Nobody asks you to pay in first.",
         "असली टैक्स और शुल्क रकम में से कट जाते हैं। कोई पहले पैसे जमा नहीं करवाता।"), True),
    Signal("advance_token", 0.55, "payment", _p(
        r"\b(?:army|cisf|crpf|navy|bsf|posted|transferred|abroad|out of (?:town|station|india)|overseas)\b[^\n]{0,110}\b(?:pay|send|transfer|token|advance|gate ?pass)\b[^.!?\n]{0,40}(?:\d|token|advance|gate ?pass)",
        r"\b(?:gate ?pass)\b[^.!?\n]{0,40}\b(?:pay|fee|charge|\d{3,})"),
        ("Wants an advance for something you have not seen", "बिना देखी चीज़ के लिए पहले पैसे मांगता है"),
        ("Fake sellers and landlords say they are posted away so you cannot visit. See it in person before paying.",
         "नकली विक्रेता और मकान मालिक कहते हैं कि वे बाहर हैं ताकि आप मिल न सकें। पैसे देने से पहले खुद देखें।")),
    Signal("stranger_friend", 0.5, "investment", _p(
        r"\bwrong number\b[^\n]{0,160}\b(?:kind|friends?|nice|trading|gold|crypto|invest\w*|futures|fate|chat)\b",
        r"\b(?:my (?:uncle|aunt|mentor|teacher)|i can teach you|teach you)\b[^\n]{0,70}\b(?:trad\w+|gold|crypto|futures|analysis|earn|invest\w*)\b"),
        ("A stranger becomes friendly, then talks about investing", "अनजान व्यक्ति दोस्ती करके निवेश की बात करता है"),
        ("This 'wrong number' story is a known script. The friendship lasts until you invest.",
         "'गलत नंबर' वाली यह कहानी जानी-मानी चाल है। दोस्ती तभी तक है जब तक आप पैसा न लगा दें।")),
    Signal("wrong_transfer", 0.62, "payment", _p(
        r"\b(?:sent|transferr?ed|credited|paid)\b[^.!?\n]{0,60}\b(?:by mistake|mistakenly|wrongly|accidentally)\b",
        r"\b(?:by mistake|mistakenly|accidentally|galti se)\b[^.!?\n]{0,60}\b(?:sent|transferr?ed|credited|paid|bhej\w*|return|refund)",
        r"\bgalti se\b[^!?\n]{0,70}\b(?:chala gaya|aa gaya|ho gaya|wapas|return|bhej\w*)\b",
        r"\b(?:sent|paid|transferr?ed)\b[^\n]{0,80}\b(?:but|instead|extra)\b[^\n]{0,60}\b(?:give back|return|send back|refund)\b",
        r"\b(?:sent|sending) you\b[^.!?\n]{0,30}\b(?:money|₹|rs|amount)\b[^\n]{0,50}\b(?:accept|approve|click)\b",
        r"गलती से[^।\n]{0,60}(?:भेज|ट्रांसफर|वापस|लौटा|चले गए)"),
        ("Claims money was sent to you by mistake", "कहता है कि गलती से पैसे भेज दिए"),
        ("A common trick. Check your real bank balance first, and let the bank handle any reversal.",
         "यह आम चाल है। पहले अपना असली बैलेंस देखें और पैसे लौटाने का काम बैंक को करने दें।")),
    Signal("account_threat", 0.5, "bank", _p(
        rf"{BANKISH}[^.!?\n]{{0,60}}\b(?:block(?:ed)?|suspend(?:ed)?|deactivat\w+|frozen|freeze|closed?|deleted|locked|disabled?|restricted|blacklisted|band)\b",
        rf"\b(?:block(?:ed)?|suspend(?:ed)?|deactivat\w+|frozen|locked|restricted)\b[^.!?\n]{{0,40}}{BANKISH}",
        r"(?:खाता|खाते|कार्ड|अकाउंट|सिम)[^।\n]{0,40}(?:बंद|ब्लॉक|निलंबित)"),
        ("Threatens to block your account", "खाता बंद करने की धमकी देता है"),
        ("Fear makes people act without checking. Call the number printed on your bank card instead.",
         "डर में लोग बिना जांचे कदम उठा लेते हैं। इसके बजाय अपने बैंक कार्ड पर छपे नंबर पर कॉल करें।"), True),
    Signal("kyc_update", 0.42, "bank", _p(
        r"\b(?:update|complete|verify|pending|expired?|incomplete|link|re-?verify|renew)\b[^.!?\n]{0,35}\b(?:e-?kyc|kyc|pan(?: card| number)?|aadhaa?r)\b",
        r"\b(?:e-?kyc|kyc|pan card|pan|aadhaa?r)\b[^.!?\n]{0,35}\b(?:update|updation|pending|expired?|incomplete|not (?:linked|updated|verified)|suspended|verify|verification|will expire|required)\b",
        r"(?:केवाईसी|kyc|आधार|पैन)[^।\n]{0,30}(?:अपडेट|सत्यापित|पूरा|समाप्त|लंबित)"),
        ("Asks you to update KYC, PAN or Aadhaar", "KYC, PAN या आधार अपडेट करने को कहता है"),
        ("Real KYC is done in the bank's own app or at a branch, not through a link or number in a message.",
         "असली KYC बैंक के अपने ऐप या शाखा में होता है, संदेश में आए लिंक या नंबर से नहीं।"), True),
    Signal("disconnection", 0.6, "bill", _p(
        r"\b(?:electricity|power|bijli|gas|water|broadband|connection|light)\b[^.!?\n]{0,60}\b(?:disconnect\w*|cut(?: off)?|kat(?:a|i|ne|egi)?|stopped|terminated)\b",
        r"\b(?:disconnect\w*|cut off)\b[^.!?\n]{0,50}\b(?:electricity|power|gas|tonight|bill)\b",
        r"बिजली[^।\n]{0,50}(?:काट|कट|बंद)"),
        ("Threatens to cut your electricity, gas or phone", "बिजली, गैस या फोन काटने की धमकी देता है"),
        ("Suppliers do not cut a connection the same night by text. Check dues in the official app.",
         "कंपनियां संदेश भेजकर उसी रात कनेक्शन नहीं काटतीं। बकाया राशि आधिकारिक ऐप में देखें।"), True),
    Signal("call_officer", 0.42, None, _p(
        r"\b(?:call|contact|whatsapp|dial|speak to|reach|sampark)\b[^.!?\n]{0,45}\b(?:officer|executive|manager|inspector|department|helpline|support|customer care|desk|adhikari|agent|advocate)\b",
        r"\b(?:officer|executive|inspector|adhikari)\b[^.!?\n]{0,30}\b(?:call|contact|number|mobile)\b",
        r"(?:अधिकारी|ऑफिसर|कस्टमर केयर)[^।\n]{0,40}(?:कॉल|संपर्क|फोन)"),
        ("Pushes you to call an 'officer' or 'support'", "'अधिकारी' या 'सपोर्ट' को कॉल करने पर ज़ोर देता है"),
        ("The person who answers is part of the scam. Find the number yourself on the official website.",
         "फोन उठाने वाला भी ठग होता है। नंबर खुद आधिकारिक वेबसाइट से लें।")),
    Signal("digital_arrest", 0.88, "police", _p(
        r"\bdigital(?:ly)? (?:arrest\w*|custody|house arrest)\b", r"डिजिटल (?:अरेस्ट|गिरफ्तार)",
        r"\b(?:stay|remain|keep|join|come|be)\b[^.!?\n]{0,30}\b(?:video ?call|skype|zoom|camera)\b[^.!?\n]{0,80}\b(?:arrest\w*|police|cbi|investigat\w+|court|officer|statement)\b",
        r"\b(?:arrest\w*|police|cbi|investigat\w+|court|officer)\b[^.!?\n]{0,80}\b(?:on|over|via|join)\b[^.!?\n]{0,15}\b(?:video ?call|skype|zoom|whatsapp call)\b"),
        ("Claims you can be arrested or questioned over video call", "वीडियो कॉल पर गिरफ्तारी या पूछताछ का दावा"),
        ("There is no such thing as a 'digital arrest' in Indian law. Police never arrest or fine anyone on a call.",
         "भारतीय कानून में 'डिजिटल अरेस्ट' जैसा कुछ नहीं है। पुलिस कभी कॉल पर गिरफ्तार या जुर्माना नहीं करती।"), True),
    Signal("legal_threat", 0.62, "police", _p(
        r"\b(?:cbi|narcotics|ncb|enforcement directorate|customs|cyber ?crime|police|trai|supreme court|interpol|crime branch|court)\b[^.!?\n]{0,90}\b(?:arrest\w*|warrant|case|fir|money laundering|illegal|drugs|legal action|summon\w*|seized)\b",
        r"\baadhaa?r\b[^.!?\n]{0,50}\b(?:used|misused|linked|found)\b[^.!?\n]{0,70}\b(?:illegal\w*|harassment|crime|fraud|laundering|drugs|complaints?|parcel|sim)\b",
        r"\bpress \d\b[^.!?\n]{0,50}\b(?:police|cyber|officer|cbi|department|connect|speak|executive)\b",
        r"\bnon[- ]?bailable\b", r"\b(?:pay|deposit)\b[^.!?\n]{0,30}\b(?:penalty|fine)\b[^.!?\n]{0,60}\b(?:warrant|arrest|jail|court)\b",
        r"\b(?:arrest warrant|money laundering|fir)\b[^.!?\n]{0,70}\b(?:your|you|against|registered|issued|aadhaa?r|name)\b",
        r"(?:पुलिस|सीबीआई|कोर्ट|कस्टम)[^।\n]{0,60}(?:गिरफ्तार|वारंट|केस|मुकदमा)", r"(?:नशीली|ड्रग्स)[^\n]{0,60}(?:सीबीआई|पुलिस|अधिकारी)"),
        ("Threatens arrest or a police case", "गिरफ्तारी या पुलिस केस की धमकी देता है"),
        ("Real legal notices come on paper or through official portals. Hang up and call your local police station.",
         "असली कानूनी नोटिस कागज़ पर या आधिकारिक पोर्टल से आते हैं। फोन काटें और अपने थाने में पूछें।")),
    Signal("secrecy", 0.5, "police", _p(
        r"\b(?:do not|don't|dont|never)\b[^.!?\n]{0,15}\b(?:tell|inform|discuss with|talk to|disclose to)\b[^.!?\n]{0,30}\b(?:any ?one|family|bank|police|others|wife|husband|parents|friends)\b",
        r"\bkeep (?:this|it) (?:a )?(?:secret|confidential|between us)\b", r"\bkisi ko (?:mat|na) bata\w*", r"किसी को (?:मत|न|ना) बता"),
        ("Tells you to keep it secret", "इसे छुपाने को कहता है"),
        ("Scammers isolate people because a friend or relative would spot the trick. Tell someone now.",
         "ठग लोगों को अकेला करते हैं क्योंकि परिवार या दोस्त चाल पकड़ लेंगे। अभी किसी को बताएं।")),
    Signal("parcel_problem", 0.45, "parcel", _p(
        r"\b(?:parcel|package|courier|shipment|consignment|delivery)\b[^.!?\n]{0,80}\b(?:held|hold|on hold|stuck|failed|unable to deliver|could ?n[o']t be delivered|returned|pending|suspended|incomplete address|wrong address|customs|seized|incorrect address)\b",
        r"\b(?:unable to deliver|update (?:your )?(?:delivery )?address|incomplete address|re-?delivery fee)\b",
        r"पार्सल[^।\n]{0,50}(?:रुका|वापस|पता|कस्टम)"),
        ("Says a parcel is stuck", "कहता है कि पार्सल अटक गया है"),
        ("Check the tracking number on the shop's or courier's own website, never through the message.",
         "ट्रैकिंग नंबर दुकान या कूरियर की अपनी वेबसाइट पर देखें, संदेश के लिंक से नहीं।")),
    Signal("easy_job", 0.62, "job", _p(
        r"\b(?:earn|income|salary|kama\w*|get paid|make)\b[^.!?\n]{0,40}(?:₹|rs\.?|inr|\d)[^.!?\n]{0,40}\b(?:per day|daily|a day|/day|per hour|weekly|every day|roz|from home|per task|in \d+ (?:min|hour)\w*)\b",
        r"\b(?:part[ -]?time|work from home|online|data entry|simple|easy|home based)\b[^.!?\n]{0,25}\b(?:job|work|task|income|earning)s?\b[^.!?\n]{0,90}(?:₹|rs\.?|inr|\bearn|\bdaily|whatsapp|telegram)",
        r"\b(?:like|review|rate|subscribe)\b[^.!?\n]{0,35}\b(?:youtube|videos?|hotels?|google maps?|restaurants?|channels?|products?)\b[^.!?\n]{0,60}(?:₹|rs\.?|earn|paid|money|income)",
        r"\b(?:pay\w*|earn|get|₹|rs\.?)\s?[^.!?\n]{0,25}\b(?:per|for (?:each|every)|a)\s+(?:\w+ )?(?:review|like|video|task|rating|click|post|follow)\b",
        r"\b(?:copy[ -]?paste|typing|form filling|cart|rating|reviews?) (?:work|job|tasks?)\b|\b(?:recharge|prepaid)\b[^.!?\n]{0,20}\b(?:to begin|to start|tasks?)\b",
        r"(?:घर बैठे|रोज|प्रतिदिन)[^।\n]{0,40}(?:कमा|₹|रुपये)"),
        ("Offers easy money for simple tasks", "आसान काम के बदले मोटी कमाई का लालच"),
        ("The first small payments are bait. Later you are asked to deposit money, which you never get back.",
         "पहले छोटे भुगतान चारा होते हैं। बाद में पैसे जमा करवाए जाते हैं, जो कभी वापस नहीं मिलते।")),
    Signal("advance_fee", 0.55, None, _p(
        r"\b(?:pay|deposit|transfer|send|submit)\b[^.!?\n]{0,45}\b(?:registration|processing|security deposit|security|activation|file charge|clearance|customs duty|gst|refundable|verification|handling|courier|token|joining|training|insurance)\b(?!\s+(?:formalit\w*|letter|process|documents?|link|code|number|session|date))(?:[^.!?\n]{0,15}\b(?:fees?|charges?|amount|deposit|duty)\b)?",
        r"\b(?:registration|processing|activation|file|clearance|refundable|handling|joining|release|unlock|training|uniform|training and uniform|insurance|kit|verification)\s+(?:fees?|charges?|amount|deposit)\b[^.!?\n]{0,50}(?:₹|rs\.?|inr|\d{2,}|\bpay\b|deposit)",
        r"(?:फीस|शुल्क|चार्ज)[^।\n]{0,30}(?:जमा|भेज|भुगतान)"),
        ("Asks for a fee before you get anything", "कुछ मिलने से पहले फीस मांगता है"),
        ("Real employers, lenders and prize draws do not ask you to pay first.",
         "असली कंपनियां, बैंक या इनामी योजनाएं पहले पैसे नहीं मांगतीं।")),
    Signal("guaranteed_returns", 0.7, "investment", _p(
        r"\b(?:guaranteed?|assured|sure ?shot|confirmed?|risk[ -]?free|100% (?:safe|sure))\b[^.!?\n]{0,40}\b(?:returns?|profits?|income|gains?|money|tips?)\b",
        r"\b\d{2,3}\s?% (?:every|per|a|each) (?:day|week|month)\b", r"\b(?:double|triple|2x|3x|5x|10x)\b[^.!?\n]{0,30}\b(?:money|investment|amount|capital|in \d+ days?|paisa)\b",
        r"\b\d{2,4}\s?%[^.!?\n]{0,20}\b(?:returns?|profits?|gains?)\b[^.!?\n]{0,30}\b(?:daily|weekly|monthly|per (?:day|week|month)|in \d+|guarantee\w*|every \w+)\b",
        r"(?:गारंटी|पक्का)[^।\n]{0,25}(?:मुनाफा|रिटर्न|कमाई)|पैसा डबल"),
        ("Promises guaranteed profit", "पक्के मुनाफे का वादा करता है"),
        ("No honest investment can guarantee high returns. Check the adviser on SEBI's website before paying.",
         "कोई भी ईमानदार निवेश ऊंचे मुनाफे की गारंटी नहीं दे सकता। पैसे देने से पहले SEBI की वेबसाइट पर जांचें।"), True),
    Signal("trading_group", 0.45, "investment", _p(
        r"\b(?:join|add(?:ed)?|enter)\b[^.!?\n]{0,50}\b(?:group|channel|community|vip|class)\b[^.!?\n]{0,70}\b(?:stocks?|trading|ipo|crypto|tips?|invest\w*|profits?|signals?|multibagger|earn\w*)\b",
        r"\b(?:stocks?|trading|ipo|crypto|forex|bitcoin|multibagger)\b[^.!?\n]{0,70}\b(?:join|whatsapp group|telegram|vip|dm me|contact me)\b"),
        ("Invites you to a trading or tips group", "ट्रेडिंग या टिप्स ग्रुप में बुलाता है"),
        ("The other 'members' showing profits are usually fake. The app shows gains you can never withdraw.",
         "मुनाफा दिखाने वाले 'सदस्य' अक्सर नकली होते हैं। ऐप में दिखा पैसा कभी निकल नहीं पाता।")),
    Signal("prize", 0.62, "prize", _p(
        r"\b(?:won|winner|selected|lucky|jackpot|congratulations?|congrats|badhai)\b[^.!?\n]{0,80}\b(?:prize|lottery|lakhs?|crores?|iphone|car|gift|reward|voucher|cash|kbc|draw)\b",
        r"\b(?:kbc|lottery|lucky draw|jackpot)\b[^.!?\n]{0,60}\b(?:won|winner|claim|prize|number)\b",
        r"\b(?:claim|collect|redeem)\b[^.!?\n]{0,30}\b(?:prize|gift|free|jackpot)\b",
        r"(?:लॉटरी|इनाम|बधाई)[^।\n]{0,50}(?:जीत|लाख|क्लेम|मिला)"),
        ("Says you have won something", "कहता है कि आपने कुछ जीता है"),
        ("You cannot win a draw you never entered.", "जिस लॉटरी में आपने हिस्सा नहीं लिया, उसे आप जीत नहीं सकते।"), True),
    Signal("reward_points", 0.5, "prize", _p(
        r"\breward ?points?\b[^.!?\n]{0,60}\b(?:expir\w*|redeem|claim|worth|convert|lapse)\b",
        r"\b(?:redeem|claim|convert)\b[^.!?\n]{0,30}\b(?:reward ?points?|cashback)\b"),
        ("Says reward points or cashback are about to expire", "रिवॉर्ड पॉइंट या कैशबैक खत्म होने की बात"),
        ("Check points inside your bank's official app. These messages lead to pages that steal card details.",
         "पॉइंट्स अपने बैंक के आधिकारिक ऐप में देखें। ऐसे संदेश कार्ड की जानकारी चुराने वाले पेज खोलते हैं।")),
    Signal("instant_loan", 0.45, "loan", _p(
        r"\b(?:instant|pre-?approved|approved|urgent|personal|quick)\b[^.!?\n]{0,30}\bloan\b[^.!?\n]{0,80}\b(?:no (?:documents?|cibil|paper\w*|credit|income proof)|without|\d+ ?min\w*|0%|aadhaa?r only|apply now|click|low cibil|bad cibil|whatsapp)\b",
        r"\bloan\b[^.!?\n]{0,60}\b(?:no cibil|without (?:documents?|cibil|income)|low cibil|only aadhaa?r)\b",
        r"लोन[^।\n]{0,40}(?:बिना|तुरंत|मिनट)"),
        ("Offers a loan with no checks", "बिना जांच के लोन देता है"),
        ("Such apps charge hidden fees and misuse your photos and contacts. Borrow only from RBI-registered lenders.",
         "ऐसे ऐप छिपी फीस लेते हैं और आपकी फोटो व संपर्कों का गलत इस्तेमाल करते हैं। RBI-पंजीकृत संस्था से ही लोन लें।"), True),
    Signal("app_file", 0.78, None, _p(
        r"[\w-]+\.apk\b", r"\b(?:download|install|open)\b[^.!?\n]{0,30}\bapk\b", r"\bapk (?:file|link|app)\b"),
        ("Wants you to install an app file (APK)", "ऐप फ़ाइल (APK) इंस्टॉल करवाना चाहता है"),
        ("App files sent in messages can read your OTPs and empty your account. Install only from the Play Store.",
         "संदेश में आई ऐप फ़ाइल आपके OTP पढ़कर खाता खाली कर सकती है। केवल Play Store से इंस्टॉल करें।"), True),
    Signal("remote_access", 0.75, None, _p(
        r"\b(?:any ?desk|team ?viewer|quick ?support|rust ?desk|air ?droid|screen ?shar(?:e|ing) app)\b"),
        ("Wants to see or control your screen", "आपकी स्क्रीन देखना या चलाना चाहता है"),
        ("Screen-sharing apps let the caller watch you type your PIN. Banks never ask for this.",
         "स्क्रीन शेयर करने वाले ऐप से ठग आपका PIN देख लेते हैं। बैंक कभी ऐसा नहीं कहते।"), True),
    Signal("fake_challan", 0.45, "government", _p(
        r"\b(?:e-?challan|traffic (?:challan|fine|violation)|challan)\b[^.!?\n]{0,90}\b(?:pay|pending|download|click|avoid|open|link|settle)\b",
        r"\b(?:subsidy|pm[ -]?(?:kisan|awas|yojana)|government scheme|sarkari yojana|free (?:laptop|recharge|ration|scooty))\b[^.!?\n]{0,70}\b(?:claim|click|apply|register|link|update|verify)\b",
        r"\b(?:income tax|tax) refund\b[^.!?\n]{0,60}\b(?:approved|claim|verify|click|submit|update)\b",
        r"(?:योजना|सब्सिडी|चालान)[^।\n]{0,50}(?:क्लिक|लिंक|आवेदन|भुगतान)"),
        ("Uses a challan, tax refund or government scheme", "चालान, टैक्स रिफंड या सरकारी योजना का नाम लेता है"),
        ("Check directly on parivahan.gov.in, incometax.gov.in or the scheme's own .gov.in website.",
         "सीधे parivahan.gov.in, incometax.gov.in या योजना की .gov.in वेबसाइट पर जांचें।")),
    Signal("new_number", 0.55, "family", _p(
        r"\b(?:hi|hey|hello)?\s*(?:mum|mom|mummy|dad|papa|uncle|aunty|bhai|bro|beta|sir)\b[^.!?\n]{0,40}\b(?:new number|phone (?:is |got )?(?:broken?|lost|stolen|damaged)|lost my phone|changed my number)\b",
        r"\b(?:this is my|save (?:this|my)) new number\b[^\n]{0,140}\b(?:send|transfer|pay|need|urgent|money|₹|rs)\b",
        r"\b(?:accident|hospital|emergency|stuck|police station)\b[^\n]{0,90}\b(?:send|transfer|pay|need)\b[^\n]{0,30}(?:₹|rs\.?|money|amount|\d{4,}|paise)",
        r"\b(?:son|daughter|husband|wife|brother|sister|beta|beti|nephew|grandson)\b[^\n]{0,60}\b(?:police|caught|arrest\w*|jail|custody|lock ?up|accident|kidnap\w*)\b[^\n]{0,90}(?:\bpay\b|\bsend\b|\bsettle|\btransfer|₹|rs\.?|\d{4,}|\d,\d{3})",
        r"\b(?:naya number|new number)\b[^\n]{0,80}\b(?:bhej\w*|send|transfer|chahiye|need)\b",
        r"(?:एक्सीडेंट|अस्पताल|मुसीबत)[^।\n]{0,60}(?:पैसे|भेज)"),
        ("Claims to be family or a friend in trouble", "मुसीबत में फंसा परिवार या दोस्त बनता है"),
        ("Call the person on the number you already have. Voices can now be copied by AI, so ask something only they know.",
         "उस व्यक्ति को पुराने नंबर पर कॉल करें। अब AI से आवाज़ भी नकल हो सकती है, इसलिए ऐसा सवाल पूछें जो सिर्फ वही जानता हो।")),
    Signal("urgency", 0.28, None, _p(
        r"\b(?:immediately|urgent(?:ly)?|within \d+ ?(?:hours?|hrs?|min\w*)|today itself|tonight|last (?:chance|warning|date|day)|final (?:notice|warning|reminder)|act (?:now|fast)|asap|before (?:midnight|tonight)|expires? (?:today|tonight|soon)|hurry|jaldi|turant|abhi|limited (?:seats?|time|slots?))\b",
        r"(?:तुरंत|आज ही|जल्दी|अभी|आज रात|अंतिम चेतावनी)"),
        ("Rushes you", "जल्दबाज़ी कराता है"),
        ("Pressure to act now is meant to stop you from checking. A real organisation will wait.",
         "जल्दबाज़ी इसलिए कराई जाती है ताकि आप जांच न करें। असली संस्था इंतज़ार कर लेगी।")),
    Signal("click_push", 0.2, None, _p(
        r"\b(?:click|tap|visit|open|press|log ?in)\b[^.!?\n]{0,25}\b(?:here|link|below|now|this)\b", r"\b(?:click|tap|visit|open|login|update|pay|verify|apply|claim)\b[^.!?\n]{0,30}(?:https?://|www\.|[a-z0-9-]+\.[a-z]{2,}/)",
        r"(?:लिंक|यहां|यहाँ) (?:पर )?(?:क्लिक|दबाएं|खोलें)"),
        ("Pushes you to open a link", "लिंक खोलने पर ज़ोर देता है"),
        ("Type the website's address yourself or use the official app.", "वेबसाइट का पता खुद टाइप करें या आधिकारिक ऐप इस्तेमाल करें।"), True),
)

# Basic coverage of Telugu and Tamil. Far smaller than English and Hindi, so the result also
# carries a note saying so (see limited_language in analyzer.py).
MORE_PATTERNS = {
    "asks_secret": (r"(?:ఓటీపీ|otp|పిన్)[^.!?\n]{0,30}(?:చెప్పండి|పంపండి|ఇవ్వండి)", r"(?:ஓடிபி|otp|கடவுச்சொல்)[^.!?\n]{0,30}(?:சொல்லுங்கள்|அனுப்புங்கள்|பகிருங்கள்|கொடுங்கள்)"),
    "account_threat": (r"(?:ఖాతా|అకౌంట్|కార్డు?|సిమ్)[^.!?\n]{0,40}(?:బ్లాక్|నిలిపి|మూసివే|రద్దు)", r"(?:கணக்கு|கார்டு|அட்டை|சிம்)[^.!?\n]{0,40}(?:முடக்க|பிளாக்|நிறுத்த)"),
    "disconnection": (r"(?:కరెంట్|విద్యుత్)[^.!?\n]{0,50}(?:కట్|నిలిపి|తొలగి)", r"(?:மின்சார|மின் இணைப்பு|கரண்ட்)[^.!?\n]{0,50}(?:துண்டி|நிறுத்த)"),
    "prize": (r"(?:లాటరీ|బహుమతి)[^.!?\n]{0,50}(?:గెలు|లక్ష|వచ్చింది)", r"(?:லாட்டரி|பரிசு)[^.!?\n]{0,50}(?:வென்ற|லட்ச|கிடைத்த)"),
    "digital_arrest": (r"డిజిటల్ అరెస్ట్", r"டிஜிட்டல் (?:அரெஸ்ட்|கைது)"),
    "legal_threat": (r"(?:పోలీసు|సీబీఐ|కోర్టు)[^.!?\n]{0,60}(?:అరెస్ట్|కేసు|వారెంట్)", r"(?:போலீஸ்|காவல்|சிபிஐ|நீதிமன்ற)[^.!?\n]{0,60}(?:கைது|வழக்கு|வாரண்ட்)"),
    "easy_job": (r"(?:ఇంటి నుండి|ఇంటి నుంచి|రోజుకు)[^.!?\n]{0,50}(?:సంపాదించ|₹|రూపాయలు)", r"(?:வீட்டிலிருந்து|தினமும்|தினசரி)[^.!?\n]{0,50}(?:சம்பாதி|₹|ரூபாய்)"),
    "urgency": (r"(?:వెంటనే|ఈరోజే|ఈ రాత్రి|తక్షణ)", r"(?:உடனடியாக|உடனே|இன்றே|இன்றிரவு)"),
}
SIGNALS = tuple(replace(s, patterns=s.patterns + _p(*MORE_PATTERNS.get(s.id, ()))) for s in SIGNALS)
BY_ID = {s.id: s for s in SIGNALS}

LANGUAGES = ("en", "hi", "te", "ta")
_LOCALES = {lang: json.loads((Path(__file__).parent / "locales" / f"{lang}.json").read_text(encoding="utf-8")) for lang in LANGUAGES[2:]}


def words(section: str, key: str, pair: tuple[str, str], **values) -> dict[str, str]:
    """The same sentence in every language. English and Hindi live in this file, the others in locales/."""
    result = {"en": pair[0], "hi": pair[1]} | {lang: _LOCALES[lang][section].get(key, pair[0]) for lang in _LOCALES}
    return {lang: sentence.format(**values) for lang, sentence in result.items()} if values else result


def category_words(category: str) -> dict[str, str]:
    return words("categories", category, CATEGORIES[category])


def advice_words(verdict: str) -> dict[str, list[str]]:
    return {"en": list(ADVICE[verdict][0]), "hi": list(ADVICE[verdict][1])} | {lang: _LOCALES[lang]["advice"][verdict] for lang in _LOCALES}


# Signs found in links, by the people who reported a message, and by the model.
OTHER: dict[str, tuple[float, str | None, tuple[str, str], tuple[str, str]]] = {
    "link_lookalike": (0.86, None, ("Link pretends to be {brand}", "लिंक {brand} होने का दिखावा करता है"),
        ("{domain} does not belong to {brand}. It is a different website using the name.",
         "{domain} {brand} की वेबसाइट नहीं है। यह नाम का इस्तेमाल करने वाली दूसरी साइट है।")),
    "link_mismatch": (0.6, None, ("Mentions {brand} but the link goes elsewhere", "{brand} का नाम है पर लिंक कहीं और जाता है"),
        ("The message talks about {brand}, but {domain} is not one of its websites.",
         "संदेश {brand} की बात करता है, पर {domain} उसकी वेबसाइट नहीं है।")),
    "link_at_trick": (0.85, None, ("Link hides its real address", "लिंक अपना असली पता छुपाता है"),
        ("Everything before the @ is a disguise. The link really opens {domain}.",
         "@ से पहले का हिस्सा दिखावा है। लिंक असल में {domain} खोलता है।")),
    "link_ip_address": (0.7, None, ("Link is a bare number, not a name", "लिंक में नाम की जगह नंबर है"),
        ("Real companies use a named website. {domain} hides who runs it.",
         "असली कंपनियां नाम वाली वेबसाइट इस्तेमाल करती हैं। {domain} यह छुपाता है कि इसे कौन चलाता है।")),
    "link_disguised_address": (0.7, None, ("Link uses look-alike letters", "लिंक में मिलते-जुलते अक्षर हैं"),
        ("Letters from another alphabet make this address look familiar.", "दूसरी लिपि के अक्षरों से यह पता जाना-पहचाना दिखाया गया है।")),
    "link_shortened": (0.3, None, ("Link hides where it goes", "लिंक यह छुपाता है कि कहां जाएगा"),
        ("{domain} is a link shortener, so you cannot see the real website.", "{domain} लिंक छोटा करने वाली सेवा है, इसलिए असली वेबसाइट नहीं दिखती।")),
    "link_risky_ending": (0.32, None, ("Unusual website ending", "वेबसाइट का असामान्य अंत"),
        ("Addresses like {domain} are cheap to buy and often used briefly for scams.", "{domain} जैसे पते सस्ते होते हैं और अक्सर ठगी के लिए इस्तेमाल होते हैं।")),
    "link_free_host": (0.35, None, ("Page on a free hosting service", "मुफ्त होस्टिंग पर बना पेज"),
        ("Anyone can put a page on {domain}. Banks and government offices do not.", "{domain} पर कोई भी पेज बना सकता है। बैंक और सरकारी दफ्तर ऐसा नहीं करते।")),
    "link_chat_link": (0.2, None, ("Moves you to a private chat", "आपको निजी चैट में ले जाता है"),
        ("Scammers move people to WhatsApp or Telegram, away from any oversight.", "ठग लोगों को WhatsApp या Telegram पर ले जाते हैं, जहां कोई निगरानी नहीं होती।")),
    "link_not_encrypted": (0.12, None, ("Link is not secure", "लिंक सुरक्षित नहीं है"),
        ("It uses http instead of https.", "यह https की जगह http इस्तेमाल करता है।")),
    "disguised_words": (0.5, None, ("Uses disguised letters", "छुपे हुए अक्षरों का इस्तेमाल"),
        ("Letters were swapped or hidden to slip past spam filters. Honest senders do not do this.",
         "स्पैम फ़िल्टर से बचने के लिए अक्षर बदले या छुपाए गए हैं। ईमानदार लोग ऐसा नहीं करते।")),
    "reported_contact": (0.75, None, ("Contact reported by {count} people", "{count} लोगों ने इस संपर्क की शिकायत की है"),
        ("Other people reported a scam message with this same number, UPI ID or website.",
         "दूसरे लोगों ने इसी नंबर, UPI ID या वेबसाइट वाले ठगी के संदेश की शिकायत की है।")),
    "known_campaign": (0.9, None, ("Matches a scam reported by {count} people", "{count} लोगों द्वारा बताई गई ठगी से मेल खाता है"),
        ("Nearly the same message was sent to other people.", "लगभग यही संदेश दूसरे लोगों को भी भेजा गया है।")),
    "model": (0.4, None, ("Wording resembles known scams", "शब्द जानी-पहचानी ठगी जैसे हैं"),
        ("Our trained model finds this wording similar to scam messages it has learned from.",
         "हमारे प्रशिक्षित मॉडल को ये शब्द उन ठगी संदेशों जैसे लगे जिनसे उसने सीखा है।")),
}

ADVICE = {
    "high": (("Do not click, call back, pay or share any code.",
              "Block the sender and report the message here to warn others.",
              "Already paid or shared a code? Call 1930 now, then your bank. The sooner you call, the better the chance of stopping the money."),
             ("क्लिक न करें, कॉल न करें, पैसे न दें और कोई कोड साझा न करें।",
              "भेजने वाले को ब्लॉक करें और दूसरों को सावधान करने के लिए यहां रिपोर्ट करें।",
              "पैसे दे दिए या कोड बता दिया? तुरंत 1930 पर कॉल करें, फिर अपने बैंक को। जितनी जल्दी कॉल करेंगे, पैसे रुकने की संभावना उतनी ज़्यादा।")),
    "suspicious": (("Do not act on this message yet.",
                    "Contact the organisation yourself, using the number on your card, bill or its official website.",
                    "Ask someone you trust to look at it."),
                   ("अभी इस संदेश पर कोई कदम न उठाएं।",
                    "अपने कार्ड, बिल या आधिकारिक वेबसाइट पर दिए नंबर से खुद संपर्क करें।",
                    "किसी भरोसेमंद व्यक्ति को दिखाएं।")),
    "low": (("We found no known warning signs, but new scams appear every day.",
             "Never share an OTP, PIN or password, even if a message looks genuine.",
             "If you are unsure, contact the sender through a number you already trust."),
            ("हमें कोई जाना-पहचाना खतरे का संकेत नहीं मिला, पर रोज़ नई ठगी सामने आती है।",
             "संदेश असली लगे तब भी OTP, PIN या पासवर्ड कभी साझा न करें।",
             "शक हो तो पहले से भरोसेमंद नंबर पर संपर्क करें।")),
}
