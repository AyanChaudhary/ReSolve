import Workspace from "./workspace";
export const dynamic = "force-dynamic";
export default function Home() {
  return (
    <Workspace
      localDemo={
        process.env.APP_ENV === "local" &&
        process.env.APP_ORIGIN === "http://localhost:3000" &&
        process.env.LOCAL_DEMO_LOGIN === "true" &&
        !process.env.AUTH0_ISSUER
      }
      path="/"
    />
  );
}
