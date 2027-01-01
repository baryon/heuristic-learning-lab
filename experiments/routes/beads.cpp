// Supplementary audit of attainable rewards on I. Input is read from centers and 3x3 RGB masks.
#include <algorithm>
#include <iostream>
#include <string>
using namespace std;

int main(){
    string beads;
    while(cin>>beads){
        if(beads.size()!=17) return 1;
        int best[625][17][3], parent[625][17][3];
        for(auto& pile:best) for(auto& tail:pile) fill(tail,tail+3,-1);
        best[0][0][0]=0;
        int step[4]={1,5,25,125};
        for(int state=0;state<624;state++){
            for(int end=0;end<17;end++) for(int prev=0;prev<3;prev++){
                if(best[state][end][prev]<0) continue;
                for(int col=0;col<4;col++){
                    int depth=state/step[col]%5;
                    if(depth==4) continue;
                    int q=depth*4+col+1;
                    int a=beads[end]-'A', b=beads[q]-'A';
                    int link=0;
                    if(a!=b && a/4==b/4) link=1;
                    if(a!=b && a%4==b%4) link=2;
                    int value=best[state][end][prev]+(link==0?0:prev==link?4:6);
                    int next=state+step[col];
                    if(value>best[next][q][link]){
                        best[next][q][link]=value;
                        parent[next][q][link]=end*3+prev;
                    }
                }
            }
        }
        int hi=-1,last=0,prev=0;
        for(int e=1;e<17;e++) for(int p=0;p<3;p++) if(best[624][e][p]>hi){
            hi=best[624][e][p];last=e;prev=p;
        }
        string path;
        for(int state=624;state>0;){
            int col=(last-1)%4;
            int y=parent[state][last][prev];
            path.push_back('0'+col);
            last=y/3;prev=y%3;state-=step[col];
        }
        reverse(path.begin(),path.end());
        cout << hi*100/96 << ' ' << path << '\n';
    }
}
