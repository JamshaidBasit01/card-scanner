/** @type {import('next').NextConfig} */
const nextConfig = {
  // `next build` produces a static site in ./out which FastAPI serves at "/".
  output: "export",
  // /library/ -> library/index.html, so FastAPI's StaticFiles can serve it.
  trailingSlash: true,
  images: { unoptimized: true },
};
export default nextConfig;
