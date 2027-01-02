def decide(rgb):
    if len(rgb) != 33:
        return 0, "画面不全，等待"
    now = rgb[30] // 20
    if rgb[31] == 0 or not 1 <= now <= 10:
        return 0, "升降笼不在站，等待"

    seats = 5
    urgent = False
    for i in range(10):
        if rgb[3 * i + 2] != 100:
            continue
        seats -= rgb[3 * i] // 80
        if seats <= 0:
            return 1, "这一班已无法多载一队，立即发车"
        last = i + rgb[3 * i + 1] // 80
        urgent |= last <= now

    if seats == 5:
        return 0, "尚无人排队，等待"
    if now == 10:
        return 1, "最后一班，送走等候的队伍"
    if urgent:
        return 1, "有队伍即将离开，立即发车"
    if rgb[3 * now] // 80 > seats:
        return 1, "余座容不下下一拍的队伍，先发车"
    return 0, "还有空位，等一拍再看"
