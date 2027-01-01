// Independent, unpruned fixed-width enumeration of all triples and quadruples.
// Input is one copy of the complete eligible population, without the original grouping.
#include <algorithm>
#include <array>
#include <iostream>
#include <map>
#include <vector>
using namespace std;
using Table = array<int,49>;

struct Counts {
    int size, pairs, triples, quadruples;
    long long total;
};

Counts enumerate(int x,int y,const vector<Table>& rows) {
    const int n=rows.size();
    vector<vector<int>> col;
    for (int k=48;k>=0;--k) {
        if (k==x || k==y) continue;
        col.emplace_back();
        for (const Table& t:rows) col.back().push_back(t[k]);
    }
    vector<int> seen(10000), paircode(n), triplecode(n);
    int marker=0;
    Counts maxima{n,0,0,0,0};
    for (int a=1;a<47;++a) for (int b=0;b<a;++b) {
        int pairs=0;
        ++marker;
        for (int t=0;t<n;++t) {
            int key=col[a][t]*10+col[b][t];
            pairs+=seen[key]!=marker;
            seen[key]=marker;
            paircode[t]=key*10;
        }
        maxima.pairs=max(pairs,maxima.pairs);
        for (int c=0;c<b;++c) {
            int triples=0;
            ++marker;
            for (int t=0;t<n;++t) {
                int key=paircode[t]+col[c][t];
                triples+=seen[key]!=marker;
                seen[key]=marker;
                triplecode[t]=key*10;
            }
            maxima.triples=max(triples,maxima.triples);
            for (int d=0;d<c;++d) {
                int quads=0;
                ++marker;
                for (int t=0;t<n;++t) {
                    int key=triplecode[t]+col[d][t];
                    quads+=seen[key]!=marker;
                    seen[key]=marker;
                }
                maxima.quadruples=max(quads,maxima.quadruples);
            }
        }
    }
    maxima.total=marker;
    return maxima;
}

int main() {
    string s;
    vector<Table> universe;
    while (cin>>s) {
        if (s.size()!=49) return 1;
        Table t;
        for (int j=0;j<49;++j) {
            if (s[j]<'0' || s[j]>'9') return 1;
            t[j]=s[j]-'0';
        }
        universe.push_back(t);
    }
    vector<int> locations;
    for (int a=2;a<=4;++a) for (int b=2;b<=4;++b) locations.push_back(7*a+b);
    vector<pair<int,int>> starts;
    for (int x:locations) for (int y:locations) if (x<y) starts.emplace_back(x,y);
    #pragma omp parallel for num_threads(12) schedule(dynamic)
    for (int i=0;i<int(starts.size());++i) {
        auto [x,y]=starts[i];
        map<pair<int,int>,vector<Table>> groups;
        for (const auto& t:universe) groups[{t[x],t[y]}].push_back(t);
        for (const auto& entry:groups) {
            Counts r=enumerate(x,y,entry.second);
            #pragma omp critical
            cout<<x<<" "<<entry.first.first<<" "<<y<<" "<<entry.first.second<<" "
                <<r.size<<" "<<r.pairs<<" "<<r.triples<<" "<<r.quadruples<<" "<<r.total<<"\n";
        }
    }
}
