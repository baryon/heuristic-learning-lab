// Independent breadth-first search on four offsets. No policy code or solver input.
#include <algorithm>
#include <array>
#include <iostream>
#include <string>
using namespace std;

int main() {
    string image;
    while (cin >> image) {
        if (image.size()!=80) return 1;
        int contact[4][10]={}, hits[4][10]={}, nextdelta[4][10]={};
        int scale=1;
        for (int i=0; i<4; i++,scale*=10) {
            for (int j=0; j<10; j++) {
                contact[i][j] = image[20*i+9-j]=='1';
                nextdelta[i][j] = (j==9 ? -9 : 1)*scale;
                for (int x=0; x<10; x++)
                    hits[i][j] += image[20*i+x]=='1' && image[20*i+10+(x+j)%10]=='1';
            }
        }
        int parent[10000], edge[10000], depth[10000]={}, q[10000]={};
        fill(parent,parent+10000,-1);
        parent[0]=0;
        int top=1, best=-1, target=0;
        for (int head=0; head<top; head++) {
            int u=q[head], tmp=u, count=0, off[4];
            for (int i=0;i<4;i++) {
                off[i]=tmp%10;
                count+=hits[i][off[i]];
                tmp/=10;
            }
            if (count>best) {
                best=count;
                target=u;
            }
            if (depth[u]==14) continue;
            for (int i=0;i<4;i++) {
                int j=(i+1)%4;
                int w=u+nextdelta[i][off[i]]+contact[i][off[i]]*nextdelta[j][off[j]];
                if (parent[w]>=0) continue;
                parent[w]=u;
                edge[w]=i;
                depth[w]=depth[u]+1;
                q[top++]=w;
            }
        }
        string path;
        for (int v=target;v;v=parent[v]) path.push_back('0'+edge[v]);
        reverse(path.begin(),path.end());
        path.resize(14,'4');
        cout << best*100/12 << ' ' << path << ' ' << top << '\n';
    }
}
