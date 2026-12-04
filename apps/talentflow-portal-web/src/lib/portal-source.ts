import type { PortalDataSource } from "@dijione/talent-portal-ui";

/** The external portal reads only its own magic-link session API. */
import * as api from "@/lib/api";

export const EXTERNAL_SOURCE: PortalDataSource = {
  getDashboard: () => api.getDashboard(),
  listRequests: () => api.listRequests(),
  getRequest: (id) => api.getRequest(id),
  listRequestCandidates: (id) => api.listRequestCandidates(id),
  getCandidateReview: (id) => api.getCandidateReview(id),
  listInterviews: () => api.listInterviews(),
  href: (path) => path,
  cacheKey: ["external"],
  isNotFound: (error) => error instanceof api.ApiError && error.status === 404,
};
