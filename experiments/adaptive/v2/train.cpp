// Deterministic synthetic states and finite horizon fitted value iteration.
// No command-line inputs, task imports, real trajectories or evaluation labels.
#include <algorithm>
#include <array>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <random>
#include <vector>
using namespace std;

constexpr int D=176, FIT=48000, HOLD=6000;
using Vector = array<double,D>;
Vector coefficients[10];
struct State {
    int w[4]{},c[5]{},a[5]{},b[5]{},hot[3]{};
};
struct Order { int v,q,price; };
mt19937 engine(360101);
int draw(int n) {
    unsigned int m=n,t=(0u-m)%m,x;
    do x=engine(); while(x<t);
    return x%m;
}
Order sample(int hot) {
    int v=draw(7),q=1+draw(3);
    return {v<5?v:hot,q,2+q+draw(3)};
}
void advance(State& s,int v,int lake,int cost) {
    s.w[lake]-=cost;
    s.c[v]=min(2,s.c[v]+1);
}

// Generate prefixes with random exploration and a short-sighted legal player.
// Each complete path contributes a single state per horizon to its own split.
vector<State> sets[10];
void generate() {
    State s;
    int low=draw(4)==0?5:4;
    for (auto &x:s.w) x=low+draw(3);
    int edges[6][2]={{0,1},{0,2},{0,3},{1,2},{1,3},{2,3}};
    for (int v=0;v<5;v++) {
        swap(edges[v],edges[v+draw(6-v)]);
        int j=draw(2);
        s.a[v]=edges[v][j]; s.b[v]=edges[v][1-j];
    }
    for (int &x:s.hot) x=draw(5);
    for (int day=0;day<11;day++) {
        if (day>=3) sets[12-day].push_back(s);
        Order today[2]={sample(s.hot[day/4]),sample(s.hot[day/4])};
        double top=-1e6;
        int lake=0,village=-1,amount=-1;
        for (int i=0;i<4;i++) if (s.w[i]<7) {
            double z=1.5-.55*s.w[i]+draw(100)*.02;
            if (z>top) { top=z; lake=i; }
        }
        for (auto [v,q,p]:today) for (int j=0;j<2;j++) {
            int i=j?s.b[v]:s.a[v];
            if (s.w[i]<q+j) continue;
            double z=p+6*(s.c[v]==1)+1*(s.c[v]==0)-1.28*(q+j)+.22*s.w[i]+draw(100)*.03;
            if (z>top) { top=z; lake=i; village=v; amount=q+j; }
        }
        if (village<0) s.w[lake]++;
        else advance(s,village,lake,amount);
    }
    sets[1].push_back(s);
}

// Interchangeable village and reservoir indices share coefficients.
// The same feature enumeration implements both prediction and design rows.
template<class F> void features(const State &s,int n,F add) {
    int days[5]={};
    for (int d=12-n;d<12;d++) ++days[s.hot[d/4]];
    double load[4]={};
    for (int v=0;v<5;v++) {
        int a=s.a[v],b=s.b[v],x=s.w[a],y=max(0,s.w[b]-1),c=s.c[v];
        int z=16*c+4*min(x,3)+min(y,3);
        double f=days[v]/double(n),p=1+2*f;
        add(z,1); add(48+z,f);
        add(96+8*c+min(x+y,7),1);
        add(128+x,p); add(136+s.w[b],p);
        if (c==1) { add(144+x,p); add(152+s.w[b],p); }
        load[a]+=p*(1+.4*(y<2));
        load[b]+=p*(.25+.75*(x<2));
    }
    int total=0;
    for (int i=0;i<4;i++) {
        int w=s.w[i]; total+=w;
        add(120+w,1);
        add(168+w,load[i]*load[i]);
    }
    for (int i=0;i<8;i++) add(160+i,max(0,total-3*i));
}

double predict(const State &s,int n) {
    double y=0;
    features(s,n,[&](int i,double x){ y+=coefficients[n][i]*x; });
    return y;
}

// Exact expectation over two i.i.d. orders, given the fitted continuation.
// Each of 63 equiprobable single-order outcomes includes the best refill.
double target(State s,int n) {
    double refill=0;
    if (n>1) {
        refill=-1e9;
        for (int i=0;i<4;i++) {
            State t=s; t.w[i]=min(7,t.w[i]+1);
            refill=max(refill,predict(t,n-1));
        }
    }
    double values[63];
    int k=0;
    for (int v=0;v<5;v++) for (int q=1;q<=3;q++) {
        double best=-1e9;
        for (int j=0;j<2;j++) {
            int i=j?s.b[v]:s.a[v];
            if (s.w[i]<q+j) continue;
            State t=s; advance(t,v,i,q+j);
            best=max(best,n>1?predict(t,n-1):0.);
        }
        best+=2+q+7*(s.c[v]==1);
        for (int p=0;p<3;p++) {
            double z=max(refill,best+p);
            values[k++]=z;
            if (v==s.hot[(12-n)/4]) { values[k++]=z; values[k++]=z; }
        }
    }
    sort(values,values+63);
    double sum=0;
    for (int i=0;i<63;i++) sum+=values[i]*(2*i+1);
    return sum/3969;
}

// A Latin hypercube per state for the four independent public orders.
// Different synthetic states and horizons use disjoint MT initializations.
double preview(const State &s,int n,int index) {
    if (n==1) return target(s,n);
    constexpr int K=32;
    mt19937 rng(36020000u+100000*n+index);
    uniform_int_distribution<int> offset(0,62);
    Order orders[4][K];
    for (int col=0;col<4;col++) {
        int peak=s.hot[(12-n+col/2)/4];
        for (int j=0;j<K;j++) {
            int t=(63*j+offset(rng))/K;
            int v=t/9;
            orders[col][j]={v>=5?peak:v,1+t%9/3,3+t%9/3+t%3};
        }
        shuffle(orders[col],orders[col]+K,rng);
    }
    double sum=0;
    for (int j=0;j<K;j++) {
        double best=-1e9;
        for (int a=0;a<8;a++) {
            State t=s;
            int gain=0;
            if (a<4) {
                auto [v,q,p]=orders[a/2][j];
                int lake=a%2?s.b[v]:s.a[v],cost=q+a%2;
                if (s.w[lake]<cost) continue;
                gain=p+7*(s.c[v]==1);
                advance(t,v,lake,cost);
            } else {
                t.w[a-4]=min(7,t.w[a-4]+1);
            }
            for (int b=0;b<8;b++) {
                State u=t;
                int score=gain;
                if (b<4) {
                    auto [v,q,p]=orders[2+b/2][j];
                    int lake=b%2?t.b[v]:t.a[v],cost=q+b%2;
                    if (t.w[lake]<cost) continue;
                    score+=p+7*(t.c[v]==1);
                    advance(u,v,lake,cost);
                } else {
                    u.w[b-4]=min(7,u.w[b-4]+1);
                }
                best=max(best,score+(n>2?predict(u,n-2):0.));
            }
        }
        sum+=best;
    }
    return sum/K;
}

// Ridge regression, solved with Cholesky, separately per horizon.
void fit(int n) {
    double gram[D][D]={};
    Vector rhs{};
    vector<double> y(FIT+HOLD);
    #pragma omp parallel for num_threads(16) schedule(static)
    for (int i=0;i<FIT+HOLD;i++) y[i]=preview(sets[n][i],n,i);
    for (int r=0;r<FIT;r++) {
        Vector x{};
        features(sets[n][r],n,[&](int j,double value){x[j]+=value;});
        for (int i=0;i<D;i++) if (x[i]) {
            rhs[i]+=x[i]*y[r];
            for (int j=0;j<=i;j++) gram[i][j]+=x[i]*x[j];
        }
    }
    for (int i=0;i<D;i++) {
        gram[i][i]+=8.;
        for (int j=0;j<=i;j++) {
            for (int h=0;h<j;h++) gram[i][j]-=gram[i][h]*gram[j][h];
            if (j==i) gram[i][i]=sqrt(gram[i][i]);
            else {
                gram[i][j]/=gram[j][j];
                rhs[i]-=gram[i][j]*rhs[j];
            }
        }
        rhs[i]/=gram[i][i];
    }
    for (int i=D-1;i>=0;i--) {
        for (int j=i+1;j<D;j++) rhs[i]-=gram[j][i]*coefficients[n][j];
        coefficients[n][i]=rhs[i]/gram[i][i];
    }
    double error[2]={};
    for (int r=0;r<FIT+HOLD;r++) {
        double e=predict(sets[n][r],n)-y[r];
        error[r>=FIT]+=e*e;
    }
    cout<<"{\"days\":"<<n<<",\"train_rmse\":"<<sqrt(error[0]/FIT)
        <<",\"holdout_rmse\":"<<sqrt(error[1]/HOLD)<<",\"weights\":[";
    for (int i=0;i<D;i++) cout<<(i?",":"")<<coefficients[n][i];
    cout<<"],\"checks\":[";
    for (int i=0;i<3;i++) {
        State &s=sets[n][FIT+i];
        cout<<(i?",":"")<<"[";
        for (auto x:s.w) cout<<x<<",";
        for (auto x:s.c) cout<<x<<",";
        for (auto x:s.a) cout<<x<<",";
        for (auto x:s.b) cout<<x<<",";
        for (auto x:s.hot) cout<<x<<",";
        cout<<predict(s,n)<<"]";
    }
    cout<<"]}"<<endl;
}

int main() {
    cout<<setprecision(14);
    for (int i=0;i<FIT+HOLD;i++) generate();
    for (int n=1;n<=9;n++) fit(n);
}
