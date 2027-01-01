# 第一次算术检查的错误写法。当第一拍无机可用时 max 仅收到一个整数。
def failed(matrices):
    return tuple(map(max, *(m[0] for m in matrices)))
# 第一拍全锁且下一拍四机解锁时，原表达式 5**(-1) 会引入浮点。
def float_issue(fixed,rest,alternatives):
    return fixed * rest**alternatives * 5**(3-alternatives)
