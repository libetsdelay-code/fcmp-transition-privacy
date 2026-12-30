.libPaths(c("/data/Rlib", .libPaths()))
source("/data/bjr.R")
source("/data/patra-sen.R")
library(future)
plan(multisession, workers=8)

args <- commandArgs(trailingOnly=TRUE)
label <- args[1]
infile <- paste0("/data/windows100k/rings_transformed_", label, ".csv")
outdir <- "/data/windows100k"
y <- as.matrix(read.csv(infile, header=FALSE))
cat("window", label, "dim", dim(y), "\n", flush=TRUE)
cdf.points <- c(0.001, (1:99)/100, 0.999)
res1 <- bjr(y, II=10, K=4, cdf.points=cdf.points, estimate.mean.sd=FALSE,
            basis="Chebychev", use.Rust=FALSE, control=list(cluster.threads=NULL))
cat("window", label, "mixing1", res1$mixing.proportions, "\n", flush=TRUE)
idx1 <- which.max(res1$mixing.proportions)
ps1 <- patra.sen.bjr(res1$cdf$CDF[, idx1], res1$cdf$cdf.points, punif, 1/16)
new.cdf.points <- approx(c(0, ps1$Fs.hat, 1), c(0, res1$cdf$cdf.points, 1), res1$cdf$cdf.points)$y
res2 <- bjr(y, II=10, K=4, cdf.points=new.cdf.points, estimate.mean.sd=FALSE,
            basis="Chebychev", use.Rust=FALSE, control=list(cluster.threads=NULL))
cat("window", label, "mixing2", res2$mixing.proportions, "\n", flush=TRUE)
idx2 <- which.max(res2$mixing.proportions)
Fn2 <- res2$cdf$CDF[, idx2]
ps2 <- patra.sen.bjr(Fn2, res2$cdf$cdf.points, punif, 1/16)
saveRDS(list(label=label, res1=res1, ps1=ps1, res2=res2, ps2=ps2),
        paste0(outdir, "/bjr_", label, ".rds"))
write.csv(data.frame(s=res2$cdf$cdf.points, Fn=Fn2, Fs=ps2$Fs.hat),
          paste0(outdir, "/patra_sen_second_", label, ".csv"), row.names=FALSE)
s <- res2$cdf$cdf.points; Fs <- ps2$Fs.hat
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
write.csv(data.frame(s=sg, raw=approx(s,Fs,xout=sg,ties="ordered")$y, beta2=Fb2),
          paste0(outdir, "/fs_smooth_", label, ".csv"), row.names=FALSE)
cat("window", label, "beta2 params", exp(rb2$par[1:4]), "w", plogis(rb2$par[5]), "val", rb2$value, "\n", flush=TRUE)
cat("window", label, "saved\n", flush=TRUE)
