def decide(rgb):
    if not isinstance(rgb, (bytes, bytearray)) or len(rgb) != 42 or rgb[10] != 255:
        return 0, "未读到进行中的画面。"

    water = [rgb[3 * i + 2] // 25 for i in range(3)]
    demand = [max(1, rgb[12 + 3 * i] // 60) for i in range(3)]

    # 将存水折成按当天耗水速度能够维持的天数。相同时优先照顾日照田。
    def priority(i):
        return water[i] / demand[i], -demand[i], i

    field = min(range(3), key=priority)
    return field, f"{field}号田存水{water[field]}，今日需水{demand[field]}，可维持天数最少。"
