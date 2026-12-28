# Requires OSPEAD bjr.R and patra-sen.R copied to /data (container paths).
.libPaths(c("/data/Rlib", .libPaths()))
source("/data/bjr.R")
source("/data/patra-sen.R")
library(future)
plan(multisession, workers=8)

y_all <- as.matrix(read.csv("/data/rings_transformed30k.csv", header=FALSE))
N <- min(nrow(y_all), 30000)
y <- y_all[1:N, , drop=FALSE]
cat("dim", dim(y), "\n", flush=TRUE)

cdf.points <- c(0.001, (1:99)/100, 0.999)
t0 <- Sys.time()
res1 <- bjr(y, II=10, K=4, cdf.points=cdf.points, estimate.mean.sd=FALSE,
            basis="Chebychev", use.Rust=FALSE, control=list(cluster.threads=NULL))
cat("first pass elapsed", as.numeric(Sys.time()-t0, units="secs"), "s\n", flush=TRUE)
cat("mixing1:", res1$mixing.proportions, "\n", flush=TRUE)
saveRDS(res1, "/data/bjr30_first.rds")

idx <- which.max(res1$mixing.proportions)
cat("selected component", idx, "mixing", res1$mixing.proportions[idx], "\n", flush=TRUE)
Fn.hat.value <- res1$cdf$CDF[, idx]
supp.points <- res1$cdf$cdf.points
ps <- patra.sen.bjr(Fn.hat.value, supp.points, punif, 1/16)
cat("patra-sen Fs.hat head/tail:", head(ps$Fs.hat), tail(ps$Fs.hat), "\n", flush=TRUE)
new.cdf.points <- approx(c(0, ps$Fs.hat, 1), c(0, supp.points, 1), supp.points)$y
cat("new cdf points range", range(new.cdf.points), "monotone", all(diff(new.cdf.points) >= 0), "\n", flush=TRUE)

t1 <- Sys.time()
res2 <- bjr(y, II=10, K=4, cdf.points=new.cdf.points, estimate.mean.sd=FALSE,
            basis="Chebychev", use.Rust=FALSE, control=list(cluster.threads=NULL))
cat("second pass elapsed", as.numeric(Sys.time()-t1, units="secs"), "s\n", flush=TRUE)
cat("mixing2:", res2$mixing.proportions, "\n", flush=TRUE)
idx2 <- which.max(res2$mixing.proportions)
Fn2 <- res2$cdf$CDF[, idx2]
ps2 <- patra.sen.bjr(Fn2, res2$cdf$cdf.points, punif, 1/16)
saveRDS(list(res1=res1, ps1=ps, res2=res2, ps2=ps2), "/data/bjr30_results.rds")
cat("saved results\n", flush=TRUE)
