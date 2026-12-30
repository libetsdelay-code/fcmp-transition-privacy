.libPaths(c("/data/Rlib", .libPaths()))
args <- commandArgs(trailingOnly=TRUE)
label <- args[1]
d <- read.csv(paste0("/data/windows/direct_pava_", label, ".csv"))
s <- d$s; Fs <- d$Fs
o <- order(s); s <- s[o]; Fs <- Fs[o]
Fs <- cummax(pmin(pmax(Fs,0),1))
if (s[1] > 0) { s <- c(0,s); Fs <- c(0,Fs) }
if (s[length(s)] < 1) { s <- c(s,1); Fs <- c(Fs,max(Fs)) }
Fs[length(Fs)] <- 1
obj <- function(p) {
  a1 <- exp(p[1]); b1 <- exp(p[2]); a2 <- exp(p[3]); b2 <- exp(p[4]); w <- plogis(p[5])
  sum((w*pbeta(s,a1,b1) + (1-w)*pbeta(s,a2,b2) - Fs)^2)
}
rb2 <- optim(c(0,0,1,1,0), obj, method="Nelder-Mead", control=list(maxit=5000))
sg <- seq(0,1,length.out=10001)
Fb2 <- plogis(rb2$par[5])*pbeta(sg,exp(rb2$par[1]),exp(rb2$par[2])) +
       (1-plogis(rb2$par[5]))*pbeta(sg,exp(rb2$par[3]),exp(rb2$par[4]))
out <- data.frame(s=sg, raw=approx(s,Fs,xout=sg,ties="ordered")$y, beta2=Fb2)
write.csv(out, paste0("/data/windows/fs_smooth_", label, ".csv"), row.names=FALSE)
cat("label",label,"params",exp(rb2$par[1:4]),"w",plogis(rb2$par[5]),"val",rb2$value,"\n")
