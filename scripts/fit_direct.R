# Reads /data/direct_pava.csv in the R container; writes /data/fs_direct_smooth.csv.
.libPaths(c("/data/Rlib", .libPaths()))
d <- read.csv("/data/direct_pava.csv"); s <- d$s; Fs <- d$Fs
# remove duplicate s? keep
fit_beta2 <- function(s, Fs) {
  obj <- function(p) {
    a1 <- exp(p[1]); b1 <- exp(p[2]); a2 <- exp(p[3]); b2 <- exp(p[4]); w <- plogis(p[5])
    sum((w*pbeta(s, a1, b1) + (1-w)*pbeta(s, a2, b2) - Fs)^2)
  }
  optim(c(0,0,1,1,0), obj, method="Nelder-Mead", control=list(maxit=5000))
}
rb2 <- fit_beta2(s, Fs)
cat("Beta2 direct params:", exp(rb2$par[1:4]), "w", plogis(rb2$par[5]), "value", rb2$value, "\n")
sg <- seq(0,1,length.out=10001)
Fb2 <- plogis(rb2$par[5])*pbeta(sg, exp(rb2$par[1]), exp(rb2$par[2])) + (1-plogis(rb2$par[5]))*pbeta(sg, exp(rb2$par[3]), exp(rb2$par[4]))
out <- data.frame(s=sg, raw=approx(s, Fs, xout=sg, ties="ordered")$y, beta2=Fb2)
write.csv(out, "/data/fs_direct_smooth.csv", row.names=FALSE)
