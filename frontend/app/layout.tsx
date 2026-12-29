import "@fontsource-variable/inter";
import "./globals.css";
import SingleHistory from "./single-history";

export const metadata = {
  manifest: "/manifest.webmanifest",
  title: "DSA Mastery · Study workspace",
};

export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <SingleHistory />
        {children}
      </body>
    </html>
  );
}
