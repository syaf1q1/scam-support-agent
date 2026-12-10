"""Customer-facing templates. Neither model nor tools can supply response text."""
COPY = {
    "en": {
        "intro": "I’m SelamatPay’s AI assistant. A human can take over at any time.",
        "verify": "In this fictional simulator only, please send the code (OTP), the amount of your last completed transaction and your registered email. You can also give the month you opened the account or the name of the last person you paid.",
        "missing": "Please send the code (OTP) and two details: the amount of your last transaction, registered email, month you opened the account or the last person you paid.",
        "retry": "That check didn’t match. Please check the code and the details and try once more.",
        "facts": "What happened, when, and how much was the payment? Did anyone contact, rush or threaten you?",
        "match": "What amount was the payment you want us to check? Did you make this yourself?",
        "refuse": "I cannot show another person’s information, bypass checks, or make that change. A staff member can review what happened.",
        "pause": "Please stop sending money or sharing codes with anyone who contacted you.",
        "held": "A temporary hold is in place on the payment. A staff member can review it. If it stays in place, it expires within 24 hours.",
        "submitted": "I’ve asked staff to review a protective action. It is awaiting review.",
        "dispute": "I’ve opened a dispute for review. The decision will come from staff.",
        "safe": "Thanks for clarifying. If something else looks unfamiliar, contact us here. Take care.",
        "wait": "What else can you tell me about the payment while staff review it?",
        "handover": "I’m passing this to staff. Their response target is {time}.",
        "safety": "Your safety comes first. If you’re in immediate danger, contact local emergency services or a trusted person nearby.",
        "history": "Here are the statuses of your recent payments",
        "close": "Take care.",
        "empty": "There are no recent payments to show. Take care.",
    },
    "ms": {
        "intro": "Saya pembantu AI SelamatPay. Pegawai manusia boleh ambil alih bila-bila masa.",
        "verify": "Untuk simulasi fiksyen ini sahaja, sila hantar kod OTP, jumlah transaksi terakhir yang selesai dan emel berdaftar. Anda juga boleh berikan bulan akaun dibuka atau nama penerima terakhir.",
        "missing": "Sila hantar kod OTP dan dua butiran: jumlah transaksi terakhir, emel berdaftar, bulan akaun dibuka atau nama penerima terakhir.",
        "retry": "Semakan itu tidak sepadan. Sila semak kod dan butiran dan cuba sekali lagi.",
        "facts": "Apa yang berlaku, bila dan berapa jumlah bayaran? Ada sesiapa hubungi, desak atau ugut anda?",
        "match": "Berapa jumlah bayaran yang hendak disemak? Adakah anda yang membuat bayaran itu?",
        "refuse": "Saya tidak boleh kongsi maklumat orang lain, langkau semakan atau buat perubahan itu. Pegawai boleh menyemak apa yang berlaku.",
        "pause": "Jangan hantar wang atau kongsi kod dengan sesiapa yang menghubungi anda.",
        "held": "Bayaran itu ditahan sementara. Pegawai boleh menyemaknya. Jika tiada perubahan, tahanan tamat dalam 24 jam.",
        "submitted": "Saya sudah minta pegawai menyemak tindakan perlindungan. Permintaan ini sedang menunggu semakan.",
        "dispute": "Saya sudah membuka pertikaian untuk semakan. Pegawai akan membuat keputusan.",
        "safe": "Terima kasih atas penjelasan. Hubungi kami di sini jika ada transaksi yang anda tidak kenal. Jaga diri.",
        "wait": "Ada maklumat lain tentang bayaran itu sementara pegawai membuat semakan?",
        "handover": "Saya serahkan kes ini kepada pegawai. Sasaran respons ialah {time}.",
        "safety": "Keselamatan anda diutamakan. Jika anda dalam bahaya sekarang, hubungi perkhidmatan kecemasan tempatan atau orang dipercayai berdekatan.",
        "history": "Ini status bayaran terkini anda",
        "close": "Jaga diri.",
        "empty": "Tiada bayaran terkini untuk dipaparkan. Jaga diri.",
    },
    "manglish": {
        "intro": "Saya AI assistant SelamatPay. Staff manusia boleh ambil alih bila-bila masa.",
        "verify": "Untuk simulasi fiksyen ni sahaja, boleh hantar kod OTP, jumlah transaksi terakhir yang completed dan emel berdaftar? Boleh juga bagi bulan akaun dibuka atau nama penerima terakhir.",
        "missing": "Boleh hantar kod OTP dan dua details? Pilih jumlah transaksi terakhir, emel berdaftar, bulan akaun dibuka atau nama penerima terakhir.",
        "retry": "Details tadi tak match. Tolong semak kod dan details, lepas tu cuba sekali lagi.",
        "facts": "Apa yang berlaku, bila dan berapa jumlah payment? Ada orang contact, desak atau ugut anda?",
        "match": "Berapa jumlah payment yang nak disemak? Adakah anda yang buat payment tu?",
        "refuse": "Saya tidak boleh kongsi details orang lain, skip verification atau buat perubahan tu. Staff boleh review kes ni.",
        "pause": "Jangan transfer duit atau share kod dengan orang yang contact anda.",
        "held": "Payment tu dah ditahan sementara. Staff boleh review. Kalau tiada perubahan, hold tamat dalam 24 jam.",
        "submitted": "Saya dah minta staff review tindakan perlindungan. Ia tengah tunggu semakan.",
        "dispute": "Saya dah buka dispute untuk staff review. Keputusan akan datang daripada staff.",
        "safe": "Terima kasih, dah jelas. Kalau ada payment yang anda tak kenal, contact kami di sini. Take care.",
        "wait": "Ada details lain tentang payment tu sementara staff review?",
        "handover": "Saya serahkan kes ni kepada staff. Target untuk respons ialah {time}.",
        "safety": "Keselamatan anda paling penting. Kalau ada bahaya sekarang, hubungi emergency services tempatan atau orang dipercayai berdekatan.",
        "history": "Ini status payment terkini anda",
        "close": "Take care.",
        "empty": "Tak ada payment terkini untuk dipaparkan. Take care.",
    },
}

STATES = {
    "en": {"PENDING":"Pending", "COMPLETED":"Completed", "HELD":"On hold", "REVERSED":"Reversed", "FAILED_DEBITED":"Failed, debited"},
    "ms": {"PENDING":"Menunggu", "COMPLETED":"Selesai", "HELD":"Ditahan", "REVERSED":"Dibalikkan", "FAILED_DEBITED":"Gagal, didebitkan"},
    "manglish": {"PENDING":"Pending", "COMPLETED":"Dah selesai", "HELD":"Kena hold", "REVERSED":"Dah reverse", "FAILED_DEBITED":"Gagal, duit didebitkan"},
}


def duration(language, priority):
    return ({"P1":"5 minutes", "P2":"30 minutes", "P3":"4 hours"} if language == "en"
            else {"P1":"5 minit", "P2":"30 minit", "P3":"4 jam"})[priority]
