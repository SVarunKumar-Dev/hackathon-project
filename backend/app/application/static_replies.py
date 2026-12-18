from app.domain.entities import Language, Tone

BLOCK_REPLIES = {
    Language.ENGLISH: "I can't help with that request.",
    Language.HINDI: "माफ़ कीजिए, मैं इसमें मदद नहीं कर सकता।",
    Language.TAMIL: "மன்னிக்கவும், இந்தக் கோரிக்கையில் என்னால் உதவ முடியாது.",
    Language.HINGLISH: "Sorry, main is request mein help nahi kar sakta.",
    Language.TANGLISH: "Sorry, indha request-ku ennala help panna mudiyathu.",
}
REVIEW_REPLIES = {
    Language.ENGLISH: "I couldn't understand that. Your request has been flagged for review.",
    Language.HINDI: "मैं इसे समझ नहीं पाया। आपका अनुरोध समीक्षा के लिए भेजा गया है।",
    Language.TAMIL: "எனக்குப் புரியவில்லை. உங்கள் கோரிக்கை மதிப்பாய்வுக்கு அனுப்பப்பட்டுள்ளது.",
    Language.HINGLISH: "Main ise samajh nahi paaya. Aapki request review ke liye bhej di gayi hai.",
    Language.TANGLISH: "Enakku puriyala. Unga request-a review-ku anuppirukken.",
}

# Same meaning in a friendlier voice. Polite and neutral messages use the replies above.
_CASUAL_BLOCK = {
    Language.ENGLISH: "Sorry, can't help with that one.",
    Language.HINDI: "सॉरी, इसमें मैं मदद नहीं कर पाऊँगा।",
    Language.TAMIL: "சாரி, இதுக்கு என்னால ஹெல்ப் பண்ண முடியாது.",
    Language.HINGLISH: "Sorry yaar, isme main help nahi kar sakta.",
    Language.TANGLISH: "Sorry pa, idhukku ennala help panna mudiyathu.",
}
_CASUAL_REVIEW = {
    Language.ENGLISH: "Hmm, didn't get that. I've flagged it for review.",
    Language.HINDI: "ये समझ नहीं आया। मैंने इसे रिव्यू के लिए भेज दिया है।",
    Language.TAMIL: "இது எனக்கு புரியல. ரிவ்யூக்கு அனுப்பியிருக்கேன்.",
    Language.HINGLISH: "Yaar, ye samajh nahi aaya. Review ke liye bhej diya hai.",
    Language.TANGLISH: "Idhu enakku puriyala pa. Review-ku anuppirukken.",
}


def _pick(
    language: Language, tone: Tone, casual: dict[Language, str], default: dict[Language, str]
) -> str:
    replies = casual if tone is Tone.CASUAL else default
    return replies.get(language, replies[Language.ENGLISH])


def block_reply(language: Language, tone: Tone = Tone.NEUTRAL) -> str:
    return _pick(language, tone, _CASUAL_BLOCK, BLOCK_REPLIES)


def review_reply(language: Language, tone: Tone = Tone.NEUTRAL) -> str:
    return _pick(language, tone, _CASUAL_REVIEW, REVIEW_REPLIES)
