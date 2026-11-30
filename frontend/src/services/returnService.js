
import api from "./api";

// Customer: নিজের Return / Exchange request দেখা
export const getCustomerReturns = async () => {
  const response = await api.get("/returns/");
  return response.data;
};

// Customer: নতুন Return / Exchange request তৈরি
export const createReturnRequest = async (formData) => {
  const response = await api.post("/returns/", formData);
  return response.data;
};

// Customer: নিজের request cancel
export const cancelReturnRequest = async (id) => {
  const response = await api.post(`/returns/${id}/cancel/`);
  return response.data;
};

// Staff: সব Return / Exchange request দেখা
export const getStaffReturns = async () => {
  const response = await api.get("/staff/returns/");
  return response.data;
};

// Staff: Return shipping information
export const updateReturnShipping = async (id, data) => {
  const response = await api.post(
    `/staff/returns/${id}/shipping/`,
    data
  );
  return response.data;
};

// Staff: Returned product receive
export const receiveReturn = async (id) => {
  const response = await api.post(`/staff/returns/${id}/receive/`);
  return response.data;
};

// Staff: Inspection
export const inspectReturn = async (id, data) => {
  const response = await api.post(
    `/staff/returns/${id}/inspect/`,
    data
  );
  return response.data;
};

// Staff: Approve / Reject
export const decideReturn = async (id, data) => {
  const response = await api.post(
    `/staff/returns/${id}/decision/`,
    data
  );
  return response.data;
};

// Refund Team: Refund request list
export const getRefundRequests = async () => {
  const response = await api.get("/refund/requests/");
  return response.data;
};

// Refund Team: Process refund
export const processRefund = async (id, data) => {
  const response = await api.post(
    `/refund/requests/${id}/process/`,
    data
  );
  return response.data;
};

// Refund Team: Complete refund
export const completeRefund = async (id, data) => {
  const response = await api.post(
    `/refund/requests/${id}/complete/`,
    data
  );
  return response.data;
};

// Exchange Team: Exchange request list
export const getExchangeRequests = async () => {
  const response = await api.get("/exchange/requests/");
  return response.data;
};

// Exchange Team: Process exchange
export const processExchange = async (id, data) => {
  const response = await api.post(
    `/exchange/requests/${id}/process/`,
    data
  );
  return response.data;
};

// Exchange Team: Complete exchange
export const completeExchange = async (id, data) => {
  const response = await api.post(
    `/exchange/requests/${id}/complete/`,
    data
  );
  return response.data;
};
