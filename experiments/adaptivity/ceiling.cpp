// Offline exhaustive bound on distinguishable tables under simultaneous measurements.
// Input rows have already been partitioned by their two initial readings.
#include <algorithm>
#include <array>
#include <iostream>
#include <stdexcept>
#include <vector>
using namespace std;

struct Group {
    int x, y;
    vector<array<int,49>> rows;
};
struct Result {
    int best = 0;
    array<int,4> probes{};
    long long leaves = 0;
};

class Search {
    const Group& g;
    int n, q, cap;
    vector<int> available;
    array<vector<int>,5> prefix;
    array<int,4> path{};
    int epoch = 0;
    array<int,10000> seen{};
    Result result;

    void explore(int depth, int first) {
        if (depth>=4 || depth>=q) throw logic_error("invalid search depth");
        int factor = 1;
        for (int k=depth+1;k<q;++k) factor *= 10;
        for (int i=first; i<=int(available.size())-(q-depth); ++i) {
            if (result.best==cap) return;
            int j = available[i];
            path[depth] = j;
            ++epoch;
            int width = 0;
            for (int t=0; t<n; ++t) {
                int key = prefix[depth][t]*10+g.rows[t][j];
                prefix[depth+1][t] = key;
                if (seen[key]!=epoch) {
                    seen[key] = epoch;
                    ++width;
                }
            }
            // Each partial group can split at most ten ways per remaining sensor.
            if (depth+1==q) {
                ++result.leaves;
                if (width>result.best) {
                    result.best = width;
                    result.probes = path;
                }
            } else if (width*factor>result.best) {
                explore(depth+1,i+1);
            }
        }
    }
public:
    Search(const Group& group, int budget): g(group), n(group.rows.size()), q(budget) {
        cap=1;
        for (int k=0;k<q;++k) cap*=10;
        cap=min(cap,n);
        for (int j=0;j<49;++j) if (j!=g.x && j!=g.y) available.push_back(j);
        for (auto& v:prefix) v.resize(n);
    }
    Result solve() {
        explore(0,0);
        return result;
    }
};

int main() {
    int count;
    if (!(cin>>count) || count<=0) return 1;
    vector<Group> groups(count);
    for (auto& g:groups) {
        int n;
        if (!(cin>>g.x>>g.y>>n) || n<=0) return 1;
        g.rows.resize(n);
        for (auto& row:g.rows) {
            string s;
            if (!(cin>>s) || s.size()!=49) return 1;
            for (int j=0;j<49;++j) {
                if (s[j]<'0'||s[j]>'9') return 1;
                row[j]=s[j]-'0';
            }
        }
    }
    vector<array<Result,3>> answers(count);
    #pragma omp parallel for schedule(dynamic,1) num_threads(12)
    for (int i=0;i<count;++i)
        for (int q=2;q<=4;++q)
            answers[i][q-2]=Search(groups[i],q).solve();
    for (const auto& group:answers) {
        for (int q=2;q<=4;++q) {
            const Result& r=group[q-2];
            cout<<r.best<<' '<<r.leaves;
            for (int j=0;j<q;++j) cout<<' '<<r.probes[j];
            cout<<'\n';
        }
    }
}
