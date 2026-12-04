"use client";

import { CandidateReviewScreen } from "@dijione/talent-portal-ui";
import { useParams } from "next/navigation";

export default function CandidateReviewPage() {
  const params = useParams<{ applicationId: string }>();
  return <CandidateReviewScreen applicationId={Number(params.applicationId)} />;
}
