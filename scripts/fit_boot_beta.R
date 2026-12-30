.libPaths(c("/data/Rlib", .libPaths()))
library(parallel)

map_success <- function(s, F) {
  F <- pmin(pmax(F, 0), 1)
  for (i in 2:length(F)) if (F[i] < F[i-1]) F[i] <- F[i-1]
  n <- length(s)
  dx <- s[-1] - s[-n]
  mass <- F[-1] - F[-n]
  dens <- ifelse(dx > 0, mass/dx, 0)
  ord <- order(dens)
  dens <- dens[ord]; dx <- dx[ord]; mass <- mass[ord]
  succ <- 0; below <- 0; i <- 1; m <- length(dens)
  while (i <= m) {
    j <- i; d0 <- dens[i]
    while (j < m && abs(dens[j+1] - d0) < 1e-12) j <- j + 1
    if (j >= i) succ <- succ + sum(mass[i:j] * (below^15))
    below <- below + sum(dx[i:j])
    i <- j + 1
  }
  succ
}

fit_one <- function(sub) {
  b <- sub$b[1]
  s <- sub$s; Fs <- sub$Fs
  o <- order(s); s <- s[o]; Fs <- Fs[o]
  Fs <- cummax(pmin(pmax(Fs, 0), 1))
  if (s[1] > 0) { s <- c(0, s); Fs <- c(0, Fs) }
  if (s[length(s)] < 1) { s <- c(s, 1); Fs <- c(Fs, max(Fs)) }
  Fs[length(Fs)] <- 1
  obj <- function(p) {
    a1 <- exp(p[1]); b1 <- exp(p[2]); a2 <- exp(p[3]); b2 <- exp(p[4]); w <- plogis(p[5])
    sum((w*pbeta(s, a1, b1) + (1-w)*pbeta(s, a2, b2) - Fs)^2)
  }
  rb2 <- optim(c(0,0,1,1,0), obj, method="Nelder-Mead", control=list(maxit=5000))
  sg <- seq(0, 1, length.out=10001)
  Fb2 <- plogis(rb2$par[5])*pbeta(sg, exp(rb2$par[1]), exp(rb2$par[2])) +
         (1-plogis(rb2$par[5]))*pbeta(sg, exp(rb2$par[3]), exp(rb2$par[4]))
  succ <- map_success(sg, Fb2)
  data.frame(b=b, attack_pct=100*succ, eff=ifelse(succ>0,1/succ,NA),
             tail08=1-Fb2[round(0.8*10000)+1], tail09=1-Fb2[round(0.9*10000)+1],
             sse=rb2$value,
             a1=exp(rb2$par[1]), b1=exp(rb2$par[2]),
             a2=exp(rb2$par[3]), b2=exp(rb2$par[4]), w=plogis(rb2$par[5]))
}

args <- commandArgs(trailingOnly=TRUE)
label <- args[1]
d <- read.csv(paste0("/data/boot/boot_curves_", label, ".csv"))
parts <- split(d, d$b)
res <- mclapply(parts, fit_one, mc.cores=8)
out <- do.call(rbind, res)
write.csv(out, paste0("/data/boot/beta2_summary_", label, ".csv"), row.names=FALSE)
cat("label", label, "n", nrow(out), "done\n")
