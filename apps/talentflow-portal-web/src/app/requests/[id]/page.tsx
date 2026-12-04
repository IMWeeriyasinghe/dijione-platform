"use client";

import { RequestDetailScreen } from "@dijione/talent-portal-ui";
import { useParams } from "next/navigation";

export default function RequestDetailPage() {
  const params = useParams<{ id: string }>();
  return <RequestDetailScreen id={Number(params.id)} />;
}
