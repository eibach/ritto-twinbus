"""Register photos/7630-own/front_contrast2.jpg (4000x3000) onto front_sharp.jpg pixel coordinates.
Writes derived/registration/H_contrast2_2front.npy and derived/front_contrast2_warped.png (2212x1659)."""
import os, cv2, numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
A = cv2.imread(os.path.join(ROOT, "photos/7630-own/front_contrast2.jpg"))
Bm = cv2.imread(os.path.join(ROOT, "photos/7630-own/front_sharp.jpg"))
s = 0.6
a = cv2.cvtColor(cv2.resize(A, None, fx=s, fy=s), cv2.COLOR_BGR2GRAY)
b = cv2.cvtColor(Bm, cv2.COLOR_BGR2GRAY)
sift = cv2.SIFT_create(8000)
ka, da = sift.detectAndCompute(a, None); kb, db = sift.detectAndCompute(b, None)
m = cv2.FlannBasedMatcher({"algorithm": 1, "trees": 5}, {"checks": 64}).knnMatch(da, db, k=2)
good = [x for x, y in m if x.distance < 0.7 * y.distance]
pa = np.float32([ka[g.queryIdx].pt for g in good]) / s
pb = np.float32([kb[g.trainIdx].pt for g in good])
H, inl = cv2.findHomography(pa, pb, cv2.RANSAC, 3.0, maxIters=20000)
err = np.linalg.norm(cv2.perspectiveTransform(pa[inl.ravel() > 0][None], H)[0] - pb[inl.ravel() > 0], axis=1)
print(f"matches {len(good)}, inliers {int(inl.sum())}, median err {np.median(err):.2f} px, 90% {np.percentile(err, 90):.2f} px")
np.save(os.path.join(ROOT, "derived/registration/H_contrast2_2front.npy"), H)
W = cv2.warpPerspective(A, H, (Bm.shape[1], Bm.shape[0]), flags=cv2.INTER_AREA)
cv2.imwrite(os.path.join(ROOT, "derived/front_contrast2_warped.png"), W)
