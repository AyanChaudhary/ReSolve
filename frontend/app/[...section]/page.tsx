import { notFound, redirect } from "next/navigation";
import Workspace from "../workspace";
export const dynamic = "force-dynamic";
export default async function Section({
  params,
}: {
  params: Promise<{ section: string[] }>;
}) {
  const path = "/" + (await params).section.join("/");
  if (
    !/^\/(mastery(?:\/(?:practice|graph|journal|interview|insights|coach|history|library))?|today|progress|reviews(?:\/(?:upcoming|history))?|review\/[a-f0-9-]{36}(?:\/result)?|plan(?:\/\d{4}-\d\d-\d\d(?:\/overflow)?)?|sign-in|library(?:\/(?:new|[0-9a-f-]{36}(?:\/(?:approaches|history|submissions|sources|reconcile))?))?|imports(?:\/(?:new|(?:preview\/)?[0-9a-f-]{36}))?|settings\/connections|auth-result|onboarding\/(preferences|history|first-review)|settings(\/(profile|preferences|privacy|exports|delete))?|deletion-status)$/.test(
      path,
    )
  )
    notFound();
  if (path === "/settings") redirect("/settings/connections");
  if (
    !/^\/(today|reviews|review\/[^/]+(?:\/result)?|mastery\/practice|settings\/connections|auth-result|sign-in|deletion-status)$/.test(
      path,
    )
  )
    redirect("/today");
  return (
    <Workspace
      localDemo={
        process.env.APP_ENV === "local" &&
        process.env.APP_ORIGIN === "http://localhost:3000" &&
        process.env.LOCAL_DEMO_LOGIN === "true" &&
        !process.env.AUTH0_ISSUER
      }
      path={path}
    />
  );
}
