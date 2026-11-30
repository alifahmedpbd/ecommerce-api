
import { useEffect, useState } from "react";
import {
  getExchangeRequests,
  processExchange,
  completeExchange,
} from "../../services/returnService";

export default function ExchangeManagement() {
  const [requests, setRequests] = useState([]);
  const [loading, setLoading] = useState(true);
  const [savingId, setSavingId] = useState(null);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [forms, setForms] = useState({});

  const getErrorMessage = (err, fallback) => {
    const data = err.response?.data;

    if (typeof data === "string") return data;
    if (data?.error) return data.error;
    if (data?.detail) return data.detail;

    if (data && typeof data === "object") {
      const firstKey = Object.keys(data)[0];
      const value = data[firstKey];

      if (Array.isArray(value)) return value[0];
      if (typeof value === "string") return value;
    }

    return fallback;
  };

  const loadRequests = async () => {
    try {
      setLoading(true);
      setError("");

      const data = await getExchangeRequests();

      const list = Array.isArray(data)
        ? data
        : Array.isArray(data.results)
          ? data.results
          : [];

      setRequests(list);

      setForms((previous) => {
        const next = { ...previous };

        list.forEach((item) => {
          if (!next[item.id]) {
            next[item.id] = {
              replacement_product: "",
              replacement_courier: "",
              replacement_tracking_number: "",
            };
          }
        });

        return next;
      });
    } catch (err) {
      setError(
        getErrorMessage(err, "Failed to load exchange requests.")
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadRequests();
  }, []);

  const updateForm = (id, field, value) => {
    setForms((prev) => ({
      ...prev,
      [id]: {
        ...prev[id],
        [field]: value,
      },
    }));
  };

  const handleProcess = async (item) => {
    setError("");
    setMessage("");

    const form = forms[item.id] || {};
    const productId = String(form.replacement_product || "").trim();

    if (!productId) {
      setError("Replacement Product ID is required.");
      return;
    }

    if (!/^[1-9]\d*$/.test(productId)) {
      setError("Please enter a valid numeric Product ID.");
      return;
    }

    try {
      setSavingId(item.id);

      await processExchange(item.id, {
        replacement_product: Number(productId),
      });

      setMessage(`Exchange #${item.id} moved to processing.`);
      await loadRequests();
    } catch (err) {
      setError(
        getErrorMessage(err, "Failed to process exchange.")
      );
    } finally {
      setSavingId(null);
    }
  };

  const handleComplete = async (item) => {
    setError("");
    setMessage("");

    const form = forms[item.id] || {};

    if (
      !form.replacement_courier?.trim() ||
      !form.replacement_tracking_number?.trim()
    ) {
      setError("Courier and tracking number are required.");
      return;
    }

    try {
      setSavingId(item.id);

      await completeExchange(item.id, {
        replacement_courier: form.replacement_courier.trim(),
        replacement_tracking_number:
          form.replacement_tracking_number.trim(),
      });

      setMessage(`Exchange #${item.id} completed.`);
      await loadRequests();
    } catch (err) {
      setError(
        getErrorMessage(err, "Failed to complete exchange.")
      );
    } finally {
      setSavingId(null);
    }
  };

  if (loading) {
    return (
      <div className="p-10 text-center">
        Loading exchanges...
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-stone-50">
      <div className="max-w-7xl mx-auto px-4 py-10">

        <div className="flex flex-wrap justify-between items-center gap-3 mb-7">
          <div>
            <h1 className="text-3xl font-bold">
              Exchange Management
            </h1>

            <p className="text-gray-500 mt-1">
              Manage replacement products and delivery.
            </p>
          </div>

          <button
            type="button"
            onClick={loadRequests}
            disabled={loading}
            className="bg-gray-800 text-white px-5 py-2 rounded-lg disabled:opacity-50"
          >
            Refresh
          </button>
        </div>

        {error && (
          <div className="bg-red-100 text-red-700 p-3 rounded mb-4">
            {error}
          </div>
        )}

        {message && (
          <div className="bg-green-100 text-green-700 p-3 rounded mb-4">
            {message}
          </div>
        )}

        {requests.length === 0 ? (
          <div className="bg-white border rounded-xl p-10 text-center">
            No exchange requests available.
          </div>
        ) : (
          <div className="grid gap-6">
            {requests.map((item) => {
              const form = forms[item.id] || {};
              const saving = savingId === item.id;

              return (
                <div
                  key={item.id}
                  className="bg-white border rounded-xl shadow-sm p-6"
                >
                  <div className="flex flex-wrap justify-between gap-3 mb-5">
                    <div>
                      <h2 className="text-xl font-bold">
                        Exchange #{item.id}
                      </h2>

                      <p className="text-gray-500">
                        Order #{item.order_id} ·{" "}
                        {item.product?.name || "Product"}
                      </p>
                    </div>

                    <span className="bg-blue-100 text-blue-800 px-3 py-1 rounded-full h-fit capitalize">
                      {item.status?.replaceAll("_", " ")}
                    </span>
                  </div>

                  <div className="grid sm:grid-cols-3 gap-4 mb-5">
                    <p>
                      <b>Customer:</b>{" "}
                      {item.customer_name || "N/A"}
                    </p>

                    <p>
                      <b>Quantity:</b> {item.quantity}
                    </p>

                    <p>
                      <b>Type:</b> {item.request_type}
                    </p>
                  </div>

                  {item.status === "approved" && (
                    <div className="border-t pt-5 space-y-4">
                      <h3 className="font-bold">
                        Select Replacement Product
                      </h3>

                      <p className="text-sm text-gray-500">
                        Enter the numeric Product ID from Django Admin.
                        Do not enter SKU or product name.
                      </p>

                      <input
                        type="text"
                        inputMode="numeric"
                        value={form.replacement_product ?? ""}
                        onChange={(e) =>
                          updateForm(
                            item.id,
                            "replacement_product",
                            e.target.value.replace(/\D/g, "")
                          )
                        }
                        placeholder="Example: 24"
                        className="w-full border rounded-lg p-3"
                      />

                      <button
                        type="button"
                        onClick={() => handleProcess(item)}
                        disabled={saving}
                        className="bg-blue-600 text-white px-5 py-2 rounded-lg hover:bg-blue-700 disabled:opacity-50"
                      >
                        {saving ? "Processing..." : "Process Exchange"}
                      </button>
                    </div>
                  )}

                  {item.status === "processing" && (
                    <div className="border-t pt-5 space-y-4">
                      <h3 className="font-bold">
                        Replacement Delivery
                      </h3>

                      <input
                        type="text"
                        value={form.replacement_courier ?? ""}
                        onChange={(e) =>
                          updateForm(
                            item.id,
                            "replacement_courier",
                            e.target.value
                          )
                        }
                        placeholder="Courier Name"
                        className="w-full border rounded-lg p-3"
                      />

                      <input
                        type="text"
                        value={
                          form.replacement_tracking_number ?? ""
                        }
                        onChange={(e) =>
                          updateForm(
                            item.id,
                            "replacement_tracking_number",
                            e.target.value
                          )
                        }
                        placeholder="Tracking Number"
                        className="w-full border rounded-lg p-3"
                      />

                      <button
                        type="button"
                        onClick={() => handleComplete(item)}
                        disabled={saving}
                        className="bg-green-600 text-white px-5 py-2 rounded-lg hover:bg-green-700 disabled:opacity-50"
                      >
                        {saving ? "Completing..." : "Complete Exchange"}
                      </button>
                    </div>
                  )}

                  {item.status === "completed" && (
                    <div className="border-t pt-4 text-green-700">
                      <p className="font-semibold">
                        Exchange completed.
                      </p>

                      <p className="text-sm mt-1">
                        Courier: {item.replacement_courier || "N/A"}
                      </p>

                      <p className="text-sm">
                        Tracking: {item.replacement_tracking_number || "N/A"}
                      </p>
                    </div>
                  )}

                  {item.status === "rejected" && (
                    <p className="border-t pt-4 text-red-600">
                      This exchange request was rejected.
                    </p>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
