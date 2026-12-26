#include <string.h>
#define W 202
#define H 256
#define X0 60
static const int F[6][5]={{0,3,7,4,2},{3,2,6,7,1},{0,1,5,4,2},{1,2,6,5,1},{0,1,2,3,0},{4,5,6,7,0}};
static signed char f[H][W],n[H][W];
int loss(const int*q,const signed char*l,signed char*o,int stop){
  memset(f,0,sizeof f);memset(n,0,sizeof n);
  for(int k=0;k<6;k++){ int y0=999,y1=-999; for(int i=0;i<4;i++){int y=q[2*F[k][i]+1]; if(y<y0)y0=y; if(y>y1)y1=y;}
    if(y0<0)y0=0; if(y1>H-1)y1=H-1;
    for(int y=y0;y<=y1;y++){ double a=1e9,b=-1e9; for(int i=0;i<4;i++){ const int*p=q+2*F[k][i],*r=q+2*F[k][(i+1)&3]; int ya=p[1],yb=r[1]; double xa=p[0],xb=r[0];
        if(ya==yb){ if(ya==y){ if(xa<a)a=xa; if(xb<a)a=xb; if(xa>b)b=xa; if(xb>b)b=xb; } continue; }
        if((y<ya&&y<yb)||(y>ya&&y>yb)) continue; double x=xa+(xb-xa)*(y-ya)/(yb-ya); if(x<a)a=x; if(x>b)b=x; }
      int u=(int)(a+0.999)-X0,v=(int)(b+1e-6)-X0; if(u<0)u=0; if(v>W-1)v=W-1; for(int x=u;x<=v;x++){ f[y][x]+=F[k][4]; n[y][x]++; } } }
  int e=0; for(int y=0;y<H;y++){ for(int x=0;x<W;x++){ int s=n[y][x]?f[y][x]:-1; if(o)o[y*W+x]=s; e+=s!=l[y*W+x]; } if(e>stop) return e; } return e; }
int fit(int*q,const signed char*l){
  static const int G[]={1,2,4,8,16,32,64,128,15,240,255,17,34,68,136}; int best=loss(q,l,0,1<<30);
  for(int st=8;st;){ int better=0; for(int g=0;g<15;g++) for(int d=0;d<4;d++) for(;;){ int r[16]; memcpy(r,q,sizeof r); for(int i=0;i<8;i++) if(G[g]>>i&1){ r[2*i]+=d==0?st:d==1?-st:0; r[2*i+1]+=d==2?st:d==3?-st:0; }
      int b=loss(r,l,0,best); if(b<best){best=b;memcpy(q,r,sizeof r);better=1;} else break; }
    if(!better) st/=2; } return best; }
