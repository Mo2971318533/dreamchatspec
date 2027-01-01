SIGN_STARTS = [
    (1, 20, "水瓶座"), (2, 19, "双鱼座"), (3, 21, "白羊座"), (4, 20, "金牛座"),
    (5, 21, "双子座"), (6, 22, "巨蟹座"), (7, 23, "狮子座"), (8, 23, "处女座"),
    (9, 23, "天秤座"), (10, 24, "天蝎座"), (11, 23, "射手座"), (12, 22, "摩羯座"),
]


def sun_sign(month: int, day: int) -> str:
    name = "摩羯座"
    for sm, sd, n in SIGN_STARTS:
        if month > sm or (month == sm and day >= sd):
            name = n
    return name
