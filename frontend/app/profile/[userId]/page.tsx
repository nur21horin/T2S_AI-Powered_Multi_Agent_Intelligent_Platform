import PublicStudentProfileView from "@/components/PublicStudentProfileView";

export default async function PublicProfilePage({
  params,
}: {
  params: Promise<{ userId: string }>;
}) {
  const { userId } = await params;
  return <PublicStudentProfileView userId={userId} />;
}
