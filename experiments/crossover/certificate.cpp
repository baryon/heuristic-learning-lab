// Independent finite-horizon certificate using full states, no policies or heuristics.
// Each state has two positions and a 12-bit set of visited stamps.
#include <algorithm>
#include <array>
#include <iostream>
#include <string>
#include <vector>
using namespace std;

constexpr int SIZE=625*4096;
static int seen[SIZE],parent_state[SIZE],edge[SIZE];
int main() {
    int turn=0;
    string board;
    while (cin>>board) {
        if (board.size()!=50) return 2;
        ++turn;
        int moves[2][25][4],stamps[2][25]={},count=0;
        int dx[]={0,1,0,-1},dy[]={-1,0,1,0};
        for (int h=0;h<2;h++) for (int p=0;p<25;p++) {
            if (board[25*h+p]=='*') stamps[h][p]=1<<count++;
            for (int k=0;k<4;k++) {
                int x=p%5+dx[k],y=p/5+dy[k];
                moves[h][p][k]=(x<0||x>=5||y<0||y>=5||board[h*25+y*5+x]=='#')?p:y*5+x;
            }
        }
        if (count!=12) return 3;
        int loc[625][4],gain[625];
        for (int p=0;p<625;p++) {
            for (int k=0;k<4;k++) loc[p][k]=25*moves[0][p/25][k]+moves[1][p%25][k];
            gain[p]=stamps[0][p/25]|stamps[1][p%25];
        }
        const int start=312;
        vector<int> q(1,start);
        seen[start]=turn;
        int best=0,at=start;
        size_t first=0;
        for (int depth=0;depth<16&&best<12;depth++) {
            size_t stop=q.size();
            while (first<stop&&best<12) {
                int state=q[first++],p=state%625,mask=state/625;
                for (int k=0;k<4;k++) {
                    int next=loc[p][k],bits=mask|gain[next],id=625*bits+next;
                    if (seen[id]==turn) continue;
                    seen[id]=turn;
                    parent_state[id]=state;
                    edge[id]=k;
                    q.push_back(id);
                    int value=__builtin_popcount(bits);
                    if (value>best) {best=value;at=id;}
                }
            }
        }
        string plan;
        for (int u=at;u!=start;u=parent_state[u]) plan+=char('0'+edge[u]);
        reverse(plan.begin(),plan.end());
        plan.resize(16,'0');
        cout<<best<<' '<<plan<<' '<<q.size()<<'\n';
    }
}
