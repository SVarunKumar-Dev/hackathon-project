from app.domain.entities import Language

BLOCK_REPLIES = {
    Language.ENGLISH: "I can't help with that request.",
    Language.HINDI: "मैं इस अनुरोध में मदद नहीं कर सकता।",
    Language.TAMIL: "இந்தக் கோரிக்கையில் என்னால் உதவ முடியாது.",
    Language.HINGLISH: "Main is request mein madad nahi kar sakta.",
    Language.TANGLISH: "Indha request-la naan help panna mudiyathu.",
}
REVIEW_REPLIES = {
    Language.ENGLISH: "I couldn't understand that. Your request has been flagged for review.",
    Language.HINDI: "मैं इसे समझ नहीं पाया। आपका अनुरोध समीक्षा के लिए भेजा गया है।",
    Language.TAMIL: "எனக்குப் புரியவில்லை. உங்கள் கோரிக்கை மதிப்பாய்வுக்கு அனுப்பப்பட்டுள்ளது.",
    Language.HINGLISH: "Main ise samajh nahi paaya. Aapki request review ke liye bhej di gayi hai.",
    Language.TANGLISH: "Enakku puriyala. Ungal request review-kku anuppapattirukku.",
}


def block_reply(language: Language) -> str:
    return BLOCK_REPLIES.get(language, BLOCK_REPLIES[Language.ENGLISH])


def review_reply(language: Language) -> str:
    return REVIEW_REPLIES.get(language, REVIEW_REPLIES[Language.ENGLISH])
