import { SubmissionDetailWorkspace } from "@/components/marketplace-submission-detail";

export default async function MarketplaceSubmissionDetailPage({
  params,
}: {
  params: Promise<{ submissionId: string }>;
}) {
  const { submissionId } = await params;
  return <SubmissionDetailWorkspace submissionId={submissionId} />;
}

