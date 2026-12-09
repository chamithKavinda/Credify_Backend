"""
Credify AI Dataset Generator (Enhanced Edition)
Generates an academic-grade, realistic, diverse dataset with:
- Authentic organic reviews (detailed, concise, positive, negative, mixed, colloquial)
- Deceptive / Fake reviews (hyperbolic, bot-templated, competitor attacks, subtle paid endorsements, spam)
- Multi-label targets:
    1. label_authenticity (1 = Authentic, 0 = Fake/Deceptive/Spam)
    2. label_quality (HIGH, MEDIUM, LOW)
    3. label_sentiment (POSITIVE, NEUTRAL, NEGATIVE)
"""

import csv
import random
import os

random.seed(42)

PRODUCTS = [
    ("Electronics", ["Wireless Noise-Canceling Headphones", "Ultra HD 4K Monitor", "Ergonomic Mechanical Keyboard", "Fast-Charging Power Bank 20000mAh", "Smart Fitness Tracker Watch", "Dual-Band Wi-Fi 6 Router", "USB-C Multiport Hub", "Bluetooth Portable Speaker", "1080p Streaming Webcam", "True Wireless Earbuds"]),
    ("Appliances", ["Cordless Stick Vacuum Cleaner", "Digital Air Fryer 5.5L", "Automatic Espresso Coffee Maker", "Quiet Ultrasonic Humidifier", "Instant Heating Electric Kettle", "Compact Countertop Microwave", "Smart Robot Vacuum"]),
    ("Fashion & Apparel", ["Men's Waterproof Trail Running Shoes", "Classic Leather Bifold Wallet", "Merino Wool Thermal Sweater", "Polarized Aviator Sunglasses", "Heavy Duty Canvas Backpack", "Women's Lightweight Windbreaker"]),
    ("Home & Living", ["Ergonomic Memory Foam Pillow", "Dimmable LED Desk Lamp", "Stainless Steel Insulated Water Bottle", "Ceramic Non-Stick Frying Pan", "Aromatherapy Essential Oil Diffuser", "Adjustable Laptop Riser"]),
    ("Software & Digital", ["Cloud Backup Storage Suite", "Password Security Manager Pro", "AI Photo Enhancer Software", "Productivity Task Tracker App", "VPN Privacy Client"])
]

# --- 1. Authentic Detailed & High Quality ---
AUTHENTIC_DETAILED = [
    (
        "I have been testing this {prod} for three weeks in {scenario}. "
        "The overall build quality is sturdy and well-engineered. Setup took less than ten minutes with the clear documentation provided. "
        "The biggest highlight for me has been {positive_aspect}. "
        "On the negative side, {minor_flaw}. While slightly annoying, it does not impede regular operation. "
        "Given the price and feature set, I consider this a solid investment.",
        5, "POSITIVE", "HIGH"
    ),
    (
        "Purchased this {prod} after researching similar units for about a month. "
        "Performance during {scenario} has been reliable. {positive_aspect}, which was my primary requirement. "
        "The only caveat is {minor_flaw}. "
        "Customer service responded within 24 hours when I asked for configuration advice. Overall, 4 out of 5 stars.",
        4, "POSITIVE", "HIGH"
    ),
    (
        "I was initially hesitant, but after 40+ hours of hands-on use, this {prod} has proven itself. "
        "The materials feel premium and durable rather than cheap plastic. "
        "It excels at {positive_aspect}. Just be mindful that {minor_flaw}. "
        "Would happily recommend it to colleagues needing a dependable setup.",
        5, "POSITIVE", "HIGH"
    ),
    (
        "Honest review after two months of daily use: The unit performs solidly. "
        "Pros: {positive_aspect}, fast response time, thoughtful industrial design. "
        "Cons: {minor_flaw}, and the companion software could use a cleaner UI update. "
        "For the price point, it provides good value compared to name-brand alternatives.",
        4, "POSITIVE", "HIGH"
    ),
    # Authentic Negative High Quality
    (
        "I really wanted to like this {prod}, but unfortunately it fell short. "
        "While the exterior aesthetics are great, the unit suffers from {major_defect} during {scenario}. "
        "I contacted support and performed the suggested resets, but the problem kept recurring. "
        "Eventually returned for a full refund. Cannot recommend this model until quality control improves.",
        1, "NEGATIVE", "HIGH"
    ),
    (
        "Disappointed with this purchase. Within five days of regular use, {major_defect}. "
        "Furthermore, {minor_flaw}. For an item in this price tier, these reliability issues are unacceptable. "
        "I am switching back to my previous brand.",
        2, "NEGATIVE", "HIGH"
    )
]

# --- 2. Authentic Concise / Everyday / Conversational ---
AUTHENTIC_CONCISE = [
    ("Works exactly as described. Easy to unbox and configure. Battery easily lasts through a full day of use.", 5, "POSITIVE", "MEDIUM"),
    ("Pretty good overall. Decent construction, looks nice on my desk. Only complain is the cord is a bit short.", 4, "POSITIVE", "MEDIUM"),
    ("Does the job. Nothing fancy, but reliable for basic daily tasks. Arrived safely packaged within two days.", 3, "NEUTRAL", "MEDIUM"),
    ("Average product. Works okay for the price, but you can tell some parts are budget plastic. Fair value.", 3, "NEUTRAL", "MEDIUM"),
    ("Not bad, but not great either. It works fine for light tasks, but gets warm quickly under heavier use.", 3, "NEUTRAL", "MEDIUM"),
    ("got this for my home office setup. works pretty well so far, no major issues. happy with it.", 4, "POSITIVE", "MEDIUM"),
    ("Decent value. The controls are simple to learn. Would buy again if on sale.", 4, "POSITIVE", "MEDIUM"),
    ("Arrived on time. Package was slightly bent at the corner, but the {prod} itself was intact and works properly.", 4, "POSITIVE", "MEDIUM"),
    ("Bought this as a replacement for my older unit. It is quieter and slightly lighter. Good buy.", 4, "POSITIVE", "MEDIUM"),
    ("It is okay. Does what it says on the box, but nothing to write home about.", 3, "NEUTRAL", "MEDIUM"),
    ("Had to return it because it didn't fit my workspace dimensions. The build seemed alright though.", 2, "NEUTRAL", "MEDIUM"),
    ("Battery life is noticeably shorter than advertised. Lucky to get 4 hours instead of the promised 8.", 2, "NEGATIVE", "MEDIUM"),
    ("Buttons are stiff and uncomfortable to press repeatedly. Probably going to exchange for another model.", 2, "NEGATIVE", "MEDIUM")
]

# --- 3. Authentic Very Short / Informal ---
AUTHENTIC_SHORT = [
    ("Solid buy, does what I need.", 4, "POSITIVE", "LOW"),
    ("Works fine so far. Good price.", 4, "POSITIVE", "LOW"),
    ("Satisfied with the purchase, fast delivery.", 5, "POSITIVE", "LOW"),
    ("A bit smaller than expected, but works.", 3, "NEUTRAL", "LOW"),
    ("It's alright, does the job.", 3, "NEUTRAL", "LOW"),
    ("Stopped working after 2 weeks. Disappointed.", 1, "NEGATIVE", "LOW"),
    ("Not happy with the quality, feels flimsy.", 2, "NEGATIVE", "LOW"),
    ("Good product, fast shipping.", 5, "POSITIVE", "LOW")
]

# --- 4. Fake / Spam Hyperbolic 5-Star ---
FAKE_HYPERBOLIC = [
    (
        "BEST PRODUCT EVER IN HUMAN HISTORY!!!!!!!! WOW WOW WOW! "
        "100% LIFE CHANGING EXPERIENCE! YOU MUST BUY THIS IMMEDIATELY DO NOT HESITATE! "
        "AMAZING QUALITY FIVE BILLION STARS A++++++++++++++",
        5, "POSITIVE", "LOW"
    ),
    (
        "OMG THIS IS ABSOLUTELY MAGNIFICENT AND MIRACULOUS!!!!! "
        "Best purchase of my entire existence! Everything is perfect flawless beautiful! "
        "Ordering 50 more units right now for everyone I know! BUY BUY BUY!",
        5, "POSITIVE", "LOW"
    ),
    (
        "FANTASTIC EXCELLENT PERFECT WONDERFUL OUTSTANDING SUPERB GLORIOUS LOVE LOVE LOVE LOVE IT SO MUCH! "
        "Definite 10/10 best seller ever recommend to the whole universe!",
        5, "POSITIVE", "LOW"
    ),
    (
        "INCREDIBLE DEAL! UNBELIEVABLE QUALITY! YOU WILL NEVER REGRET THIS PURCHASE! "
        "HIGHEST RECOMMENDATION TO EVERY SINGLE PERSON ON PLANET EARTH!",
        5, "POSITIVE", "LOW"
    )
]

# --- 5. Fake Bot / Sybil / Templated Spam ---
FAKE_BOT_TEMPLATED = [
    ("This {prod} is very good {prod}. The {prod} works good. Nice item. Good item. Best quality item.", 5, "POSITIVE", "LOW"),
    ("Item received in good condition. Very nice very good very nice very good. Thanks seller for the item.", 5, "POSITIVE", "LOW"),
    ("Good product good product good product good product good product. Very satisfied with good product.", 5, "POSITIVE", "LOW"),
    ("Super quality top authentic 100% satisfaction. Nice item nice item. Recommend 5 star.", 5, "POSITIVE", "LOW"),
    ("Nice. Good. Best. Fast. Awesome. Excellent. Thank you very much.", 5, "POSITIVE", "LOW"),
    ("I am posting 5 stars because seller offered a 20 dollar free gift voucher for 5 stars feedback. Good item.", 5, "POSITIVE", "LOW"),
    ("Received free sample in exchange for 5 stars review. Everything is completely perfect no flaws.", 5, "POSITIVE", "LOW")
]

# --- 6. Fake Competitor Smear / Malicious Defamation ---
FAKE_MALICIOUS_SMEAR = [
    (
        "TOTAL SCAM SCAM SCAM! THESE PEOPLE ARE THIEVES CRIMINALS AND FRAUDS! "
        "DO NOT BUY FROM THIS COMPANY THEY WILL ROB YOUR BANK ACCOUNT! "
        "BUY FROM BRAND X INSTEAD BRAND X IS 100 TIMES SUPERIOR VISIT WWW.BRANDX-OFFICIAL.NET NOW!",
        1, "NEGATIVE", "LOW"
    ),
    (
        "WORST COMPANY IN THE ENTIRE UNIVERSE! COMPLETE CON ARTISTS! "
        "PRODUCT BLEW UP AND DESTROYED MY LIVING ROOM! REPORTED TO POLICE AND FBI! RUN AWAY!",
        1, "NEGATIVE", "LOW"
    ),
    (
        "FAKE COMPANY FAKE REVIEWS FAKE PRODUCTS! THEY SHOULD ALL BE SENT TO PRISON! "
        "DIRTY SCAMMERS DO NOT TRUST A SINGLE WORD THEY SAY ZERO STARS ZERO STARS ZERO STARS!",
        1, "NEGATIVE", "LOW"
    ),
    (
        "DO NOT BUY! DANGEROUS HAZARD HEALTH RISK TOTAL POISON! "
        "EVERYONE KNOWS THIS BRAND IS CORRUPT! COMPLETE FRAUDULENT OPERATION!",
        1, "NEGATIVE", "LOW"
    )
]

# --- 7. Promotional / Link / Phishing Spam ---
FAKE_PROMO_SPAM = [
    (
        "Guaranteed massive discount voucher! Get 90% off this {prod} by visiting: "
        "http://discount-promo-deals-online.org/coupon and claim your free cash prize! Call +1-800-DEAL-NOW!",
        5, "NEUTRAL", "LOW"
    ),
    (
        "Make 5000 dollars daily from home with automated crypto trading! Check telegram @ProfitGuruOfficial "
        "Also this {prod} is nice.",
        5, "NEUTRAL", "LOW"
    ),
    (
        "Click here for free gift cards and cashback bonuses: www.claim-your-bonus-today.biz/register "
        "Limited time promotion for this {prod}!",
        5, "NEUTRAL", "LOW"
    ),
    (
        "WhatsApp Dr Baba on +2348012345678 for instant spell, lottery numbers, and wealth! "
        "Item is also okay.",
        4, "NEUTRAL", "LOW"
    )
]

SCENARIOS = [
    "daily remote work and video conferencing",
    "frequent weekend travels and outdoor trips",
    "intensive programming and multitasking sessions",
    "cooking dinner for a family of four",
    "my evening fitness routine and sleep tracking",
    "organizing my home study desk",
    "daily office commuting and city transit",
    "general college coursework and library research"
]

POSITIVE_ASPECTS = [
    "the intuitive interface and responsive controls",
    "the long battery endurance exceeding 9 hours",
    "the crisp clarity and accurate color calibration",
    "the quiet operation even under maximum load",
    "the solid, premium metal finish and heat dissipation",
    "the effortless pairing process across multiple devices",
    "how easy it is to disassemble and clean after usage",
    "the comfortable ergonomics during prolonged sessions"
]

MINOR_FLAWS = [
    "the power cord could be at least 1 foot longer",
    "the indicator LED is slightly too bright in a dark bedroom",
    "the bundled carry pouch feels somewhat flimsy",
    "the accompanying mobile app takes a couple seconds to sync on startup",
    "the buttons are a bit stiff during the first couple days of use",
    "fingerprint smudges show up quite easily on the matte surface",
    "the quick-start manual lacks detailed troubleshooting diagrams"
]

MAJOR_DEFECTS = [
    "the internal sensor failed to register input accurately after three days",
    "it began making a persistent high-pitched whining noise under load",
    "the charging port became loose and intermittently dropped connection",
    "it abruptly stopped powering on despite trying multiple certified cables",
    "the software crashed repeatedly whenever attempting to export files",
    "the material began peeling along the side seam under normal room temperature"
]

def generate_enhanced_dataset(total_samples=2000, output_path="credify-ai-service/data/credify_reviews_dataset.csv"):
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    rows = []
    
    half = total_samples // 2

    # --- Generate 1,000 Authentic Samples ---
    # 50% detailed, 40% concise, 10% short
    for i in range(half):
        cat_info = random.choice(PRODUCTS)
        category = cat_info[0]
        prod = random.choice(cat_info[1])
        
        dice = random.random()
        if dice < 0.50:
            tpl, rating, sentiment, quality = random.choice(AUTHENTIC_DETAILED)
            text = tpl.format(
                prod=prod,
                scenario=random.choice(SCENARIOS),
                positive_aspect=random.choice(POSITIVE_ASPECTS),
                minor_flaw=random.choice(MINOR_FLAWS),
                major_defect=random.choice(MAJOR_DEFECTS)
            )
        elif dice < 0.90:
            tpl, rating, sentiment, quality = random.choice(AUTHENTIC_CONCISE)
            text = tpl.format(prod=prod)
        else:
            tpl, rating, sentiment, quality = random.choice(AUTHENTIC_SHORT)
            text = tpl.format(prod=prod)

        # Natural variation
        if random.random() < 0.15:
            text = f"Verified Purchase: {text}"
            
        rows.append({
            "product_name": prod,
            "category": category,
            "review_text": text,
            "rating": rating,
            "label_authenticity": 1,
            "label_quality": quality,
            "label_sentiment": sentiment,
            "authenticity_status": "VERIFIED"
        })

    # --- Generate 1,000 Deceptive / Fake / Spam Samples ---
    for i in range(total_samples - half):
        cat_info = random.choice(PRODUCTS)
        category = cat_info[0]
        prod = random.choice(cat_info[1])

        dice = random.random()
        if dice < 0.35:
            tpl, rating, sentiment, quality = random.choice(FAKE_HYPERBOLIC)
            status = "FLAGGED"
        elif dice < 0.65:
            tpl, rating, sentiment, quality = random.choice(FAKE_BOT_TEMPLATED)
            status = "NEEDS_REVIEW"
        elif dice < 0.85:
            tpl, rating, sentiment, quality = random.choice(FAKE_MALICIOUS_SMEAR)
            status = "FLAGGED"
        else:
            tpl, rating, sentiment, quality = random.choice(FAKE_PROMO_SPAM)
            status = "FLAGGED"

        text = tpl.format(prod=prod)
        rows.append({
            "product_name": prod,
            "category": category,
            "review_text": text,
            "rating": rating,
            "label_authenticity": 0,
            "label_quality": quality,
            "label_sentiment": sentiment,
            "authenticity_status": status
        })

    random.shuffle(rows)

    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "product_name", "category", "review_text", "rating",
            "label_authenticity", "label_quality", "label_sentiment", "authenticity_status"
        ])
        writer.writeheader()
        writer.writerows(rows)

    print(f"Generated {len(rows)} samples successfully at: {output_path}")

if __name__ == "__main__":
    generate_enhanced_dataset(total_samples=2000)
