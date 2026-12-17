from app.domain.entities import Intent, Language, ReplyContext
from app.domain.interfaces import ChatModel

_STEPS = {
    Language.ENGLISH: (
        "Open the bank app, go to Cards and choose Block card.",
        "Or call the helpline printed on the back of your card.",
        "Or visit your nearest branch with a photo ID.",
    ),
    Language.HINGLISH: (
        "Bank app kholein, Cards mein jaakar Block card chunein.",
        "Ya apne card ke peeche likhe helpline par call karein.",
        "Ya photo ID ke saath nazdiki branch jaayein.",
    ),
    Language.TANGLISH: (
        "Bank app-a open panni Cards-la Block card select pannunga.",
        "Illa card pinnadi irukkura helpline-ku call pannunga.",
        "Illa photo ID-oda pakkathula irukkura branch-ku ponga.",
    ),
    Language.HINDI: (
        "बैंक ऐप खोलें, कार्ड में जाकर कार्ड ब्लॉक चुनें।",
        "या अपने कार्ड के पीछे छपे हेल्पलाइन नंबर पर कॉल करें।",
        "या फोटो आईडी के साथ नज़दीकी शाखा जाएँ।",
    ),
    Language.TAMIL: (
        "வங்கி செயலியைத் திறந்து, கார்டுகள் பகுதியில் கார்டை முடக்கு என்பதைத் தேர்ந்தெடுக்கவும்.",
        "அல்லது உங்கள் கார்டின் பின்புறம் உள்ள உதவி எண்ணை அழைக்கவும்.",
        "அல்லது புகைப்பட அடையாள அட்டையுடன் அருகிலுள்ள கிளைக்குச் செல்லவும்.",
    ),
}

# Per language: template for each intent. {placeholders} come from ReplyContext.facts.
_T = {
    Language.ENGLISH: {
        Intent.BALANCE: "Your available balance in account {account} is {balance} (as of {as_of}).",
        Intent.RECENT_TRANSACTIONS: "Here are your last {n} transactions:\n{lines}",
        Intent.CARD_BLOCK: "I can't block your card from this chat, but here is how to do it:\n{steps}",
        Intent.LOAN_STATUS: "Your {loan_type} is {status}. The next EMI of {emi} is due on {due}. Outstanding: {outstanding}.",
        "no_loan": "I couldn't find an active loan on your profile.",
        Intent.BRANCH_TIMING: "Branch timings:\n{lines}",
        Intent.UNKNOWN: "Hello! I can help with your balance, recent transactions, blocking a card, loan status and branch timings.",
    },
    Language.HINGLISH: {
        Intent.BALANCE: "Aapke account {account} mein available balance {balance} hai ({as_of} tak).",
        Intent.RECENT_TRANSACTIONS: "Ye rahe aapke last {n} transactions:\n{lines}",
        Intent.CARD_BLOCK: "Main yahan se aapka card block nahi kar sakta, lekin aap ye steps follow karein:\n{steps}",
        Intent.LOAN_STATUS: "Aapka {loan_type} {status} hai. Agla EMI {emi}, {due} ko due hai. Baaki rakam: {outstanding}.",
        "no_loan": "Aapki profile par koi active loan nahi mila.",
        Intent.BRANCH_TIMING: "Branch ka timing:\n{lines}",
        Intent.UNKNOWN: "Namaste! Main balance, recent transactions, card block, loan status aur branch timing mein madad kar sakta hoon.",
    },
    Language.TANGLISH: {
        Intent.BALANCE: "Ungal account {account} la available balance {balance} (as of {as_of}).",
        Intent.RECENT_TRANSACTIONS: "Ungal last {n} transactions inga irukku:\n{lines}",
        Intent.CARD_BLOCK: "Ingeyirundhu ungal card-a block panna mudiyathu, aana indha steps follow pannunga:\n{steps}",
        Intent.LOAN_STATUS: "Ungal {loan_type} {status}. Next EMI {emi}, {due} anru due. Meedhi thogai: {outstanding}.",
        "no_loan": "Ungal profile la active loan edhuvum illa.",
        Intent.BRANCH_TIMING: "Branch timing:\n{lines}",
        Intent.UNKNOWN: "Vanakkam! Balance, recent transactions, card block, loan status, branch timing pathi naan help panna mudiyum.",
    },
    Language.HINDI: {
        Intent.BALANCE: "आपके खाते {account} में उपलब्ध बैलेंस {balance} है ({as_of} तक)।",
        Intent.RECENT_TRANSACTIONS: "ये रहे आपके पिछले {n} लेनदेन:\n{lines}",
        Intent.CARD_BLOCK: "मैं यहाँ से आपका कार्ड ब्लॉक नहीं कर सकता, लेकिन आप ये चरण अपनाएँ:\n{steps}",
        Intent.LOAN_STATUS: "आपका {loan_type} {status} है। अगली EMI {emi}, {due} को देय है। बकाया राशि: {outstanding}।",
        "no_loan": "आपकी प्रोफ़ाइल में कोई सक्रिय लोन नहीं मिला।",
        Intent.BRANCH_TIMING: "शाखा का समय:\n{lines}",
        Intent.UNKNOWN: "नमस्ते! मैं बैलेंस, हाल के लेनदेन, कार्ड ब्लॉक, लोन स्थिति और शाखा समय में मदद कर सकता हूँ।",
    },
    Language.TAMIL: {
        Intent.BALANCE: "உங்கள் கணக்கு {account} இல் கிடைக்கும் இருப்பு {balance} ({as_of} நிலவரப்படி).",
        Intent.RECENT_TRANSACTIONS: "உங்கள் கடைசி {n} பரிவர்த்தனைகள்:\n{lines}",
        Intent.CARD_BLOCK: "இங்கிருந்து உங்கள் கார்டை முடக்க முடியாது, ஆனால் இந்த படிகளைப் பின்பற்றுங்கள்:\n{steps}",
        Intent.LOAN_STATUS: "உங்கள் {loan_type} {status}. அடுத்த EMI {emi}, {due} அன்று செலுத்த வேண்டும். மீதமுள்ள தொகை: {outstanding}.",
        "no_loan": "உங்கள் சுயவிவரத்தில் செயலில் உள்ள கடன் இல்லை.",
        Intent.BRANCH_TIMING: "கிளை நேரம்:\n{lines}",
        Intent.UNKNOWN: "வணக்கம்! இருப்பு, சமீபத்திய பரிவர்த்தனைகள், கார்டு முடக்கம், கடன் நிலை, கிளை நேரம் பற்றி உதவுவேன்.",
    },
}


class FakeChatModel(ChatModel):
    """Deterministic template replies for tests only (no API key, no network)."""

    def generate(self, context: ReplyContext) -> str:
        language = context.language if context.language in _T else Language.ENGLISH
        templates = _T[language]
        facts = context.facts

        if context.intent is Intent.LOAN_STATUS and not facts.get("has_loan", False):
            return templates["no_loan"]

        steps = "\n".join(f"{i}. {s}" for i, s in enumerate(_STEPS[language], 1))
        lines = "\n".join(facts.get("transactions") or facts.get("hours") or [])
        return templates[context.intent].format(**{**facts, "steps": steps, "lines": lines})
