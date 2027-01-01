// Offline only. All future orders are known here, never inside the players.
#include <algorithm>
#include <cstring>
#include <iostream>

// Inventory is base 8. Each village has 0, 1 or >=2 deliveries (base 3).
constexpr int place[] = {1, 3, 9, 27, 81};
struct Order { int village, volume, premium; };
Order orders[24];
int source[5][2];
signed char memo[12][4096][243];

// The state (including the day) determines all possible future rewards.
// Scores are additive until 100, so capping the remaining gain at 100 is safe.
int remaining(int day, int water, int served) {
    if (day == 12) return 0;
    auto &answer = memo[day][water][served];
    if (answer >= 0) return answer;
    int best = 0;
    for (int i = 0; i < 4; ++i) {
        int unit = 1 << (3 * i);
        int next = water + (water / unit % 8 < 7 ? unit : 0);
        best = std::max(best, remaining(day + 1, next, served));
    }
    for (int slot = 0; slot < 2; ++slot) {
        auto [v, volume, premium] = orders[day * 2 + slot];
        int count = served / place[v] % 3;
        int next = served + (count < 2 ? place[v] : 0);
        int gain = 2 + volume + premium + (count == 1 ? 7 : 0);
        for (int channel = 0; channel < 2; ++channel) {
            int unit = 1 << (3 * source[v][channel]);
            int cost = volume + channel;
            if (water / unit % 8 >= cost)
                best = std::max(best, gain + remaining(day + 1, water - cost * unit, next));
        }
    }
    answer = static_cast<signed char>(std::min(100, best));
    return answer;
}

// check_water.py supplies the two sequences of actual states from judge.py.
int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    int n;
    if (!(std::cin >> n)) return 1;
    for (int i = 0; i < n; ++i) {
        for (auto &pair : source)
            if (!(std::cin >> pair[0] >> pair[1])) return 1;
        for (auto &o : orders)
            if (!(std::cin >> o.village >> o.volume >> o.premium)) return 1;
        std::memset(memo, -1, sizeof memo);
        for (int version = 0; version < 2; ++version) {
            for (int day = 0; day <= 12; ++day) {
                int water, served, score;
                if (!(std::cin >> water >> served >> score)) return 1;
                std::cout << std::min(100, score + remaining(day, water, served)) << ' ';
            }
        }
        std::cout << '\n';
    }
}
