import { ReviewDetailWorkspace } from "@/components/review-detail";

export default async function ReviewDetailPage({
  params,
}: {
  params: Promise<{ versionId: string }>;
}) {
  const { versionId } = await params;
  return <ReviewDetailWorkspace versionId={versionId} />;
}

