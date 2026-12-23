#include <math.h>
#include <stdlib.h>
#include <string.h>
// b: T x P probabilities (0 = blank)
// forward-backward: g (T x P) state posteriors summed per phone; returns log p
double fb(const double*b,int T,int P,const int*t,int L,double*g,int*vit){
  int S=2*L+1;double*A=calloc((size_t)T*S,8),*B=calloc((size_t)T*S,8);double lg=0;
  #define E(f,j) b[(f)*P+((j)&1?t[(j)>>1]:0)]
  A[0]=E(0,0);A[1]=E(0,1);
  for(int f=0;f<T;f++){double s=0;for(int j=0;j<S;j++){if(f){double x=A[(f-1)*S+j];if(j)x+=A[(f-1)*S+j-1];if((j&1)&&j>1&&t[j>>1]!=t[(j>>1)-1])x+=A[(f-1)*S+j-2];A[f*S+j]=x*E(f,j);}s+=A[f*S+j];}
    if(s<=0){free(A);free(B);return -1e9;}for(int j=0;j<S;j++)A[f*S+j]/=s;lg+=log(s);}
  B[(T-1)*S+S-1]=B[(T-1)*S+S-2]=1;
  for(int f=T-2;f>=0;f--){double s=0;for(int j=0;j<S;j++){double x=B[(f+1)*S+j]*E(f+1,j);if(j+1<S)x+=B[(f+1)*S+j+1]*E(f+1,j+1);if((j&1)&&j+2<S&&t[j>>1]!=t[(j>>1)+1])x+=B[(f+1)*S+j+2]*E(f+1,j+2);B[f*S+j]=x;s+=x;}for(int j=0;j<S;j++)B[f*S+j]/=s;}
  for(int i=0;i<L;i++){double m=-1;for(int f=0;f<T;f++){double x=A[f*S+2*i+1]*B[f*S+2*i+1];double z=0;for(int j=0;j<S;j++)z+=A[f*S+j]*B[f*S+j];x/=z;if(x>m){m=x;vit[i]=f;}}}
  for(int f=0;f<T;f++){double z=0;for(int j=0;j<S;j++)z+=A[f*S+j]*B[f*S+j];for(int j=0;j<S;j++)g[f*P+((j)&1?t[j>>1]:0)]+=A[f*S+j]*B[f*S+j]/z;}
  free(A);free(B);return lg;}
