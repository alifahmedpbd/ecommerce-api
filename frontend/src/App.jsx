
import { BrowserRouter, Routes, Route, useLocation } from "react-router-dom";
import { AuthProvider } from "./context/AuthContext";

import Navbar from "./components/layout/Navbar";
import Footer from "./components/layout/Footer";
import RoleRoute from "./components/common/RoleRoute";
import StaffLayout from "./components/staff/StaffLayout";

// Customer Pages
import Home from "./pages/customer/Home";
import Shop from "./pages/customer/Shop";
import ProductDetails from "./pages/customer/ProductDetails";
import Cart from "./pages/customer/Cart";
import PaymentSuccess from "./pages/customer/PaymentSuccess";
import PaymentCancel from "./pages/customer/PaymentCancel";
import CustomerDashboard from "./pages/customer/CustomerDashboard";
import Wishlist from "./pages/customer/Wishlist";
import TrackOrder from "./pages/customer/TrackOrder";
import CustomerOrderDetails from "./pages/customer/CustomerOrderDetails";
import CustomerReturns from "./pages/customer/CustomerReturns";
import CreateReturnRequest from "./pages/customer/CreateReturnRequest";

// Auth Pages
import Login from "./pages/auth/Login";
import Register from "./pages/auth/Register";
import ForgotPassword from "./pages/auth/ForgotPassword";

// Admin Pages
import AdminDashboard from "./pages/admin/AdminDashboard";
import AdminProducts from "./pages/admin/AdminProducts";
import AdminCategories from "./pages/admin/AdminCategories";
import AdminOrders from "./pages/admin/AdminOrders";
import AdminStaff from "./pages/admin/AdminStaff";
import AdminReviews from "./pages/admin/AdminReviews";

// Staff Pages
import StaffDashboard from "./pages/staff/StaffDashboard";
import StaffOrderDetails from "./pages/staff/StaffOrderDetails";
import StaffReturns from "./pages/staff/StaffReturns";
import StaffReturnDetails from "./pages/staff/StaffReturnDetails";
import RefundManagement from "./pages/staff/RefundManagement";
import ExchangeManagement from "./pages/staff/ExchangeManagement";

function AppRoutes() {
  const { pathname } = useLocation();
  const isStaffRoute = pathname === "/staff" || pathname.startsWith("/staff/");

  return (
    <>
      {!isStaffRoute && <Navbar />}

      <Routes>

          {/* Public Pages */}
          <Route path="/" element={<Home />} />
          <Route path="/shop" element={<Shop />} />
          <Route path="/products/:slug" element={<ProductDetails />} />
          <Route path="/cart" element={<Cart />} />
          <Route path="/success" element={<PaymentSuccess />} />
          <Route path="/cancel" element={<PaymentCancel />} />

          {/* Authentication */}
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route path="/forgot-password" element={<ForgotPassword />} />

          {/* Customer Pages */}
          <Route path="/dashboard" element={<CustomerDashboard />} />
          <Route path="/wishlist" element={<Wishlist />} />
          <Route path="/track-order" element={<TrackOrder />} />

          <Route
            path="/dashboard/orders/:id"
            element={
              <RoleRoute role="customer">
                <CustomerOrderDetails />
              </RoleRoute>
            }
          />

          <Route
            path="/my-returns"
            element={
              <RoleRoute role="customer">
                <CustomerReturns />
              </RoleRoute>
            }
          />

          <Route
            path="/create-return"
            element={
              <RoleRoute role="customer">
                <CreateReturnRequest />
              </RoleRoute>
            }
          />

          {/* Admin Pages */}
          <Route
            path="/admin"
            element={
              <RoleRoute role="admin">
                <AdminDashboard />
              </RoleRoute>
            }
          />

          <Route
            path="/admin/products"
            element={
              <RoleRoute role="admin">
                <AdminProducts />
              </RoleRoute>
            }
          />

          <Route
            path="/admin/categories"
            element={
              <RoleRoute role="admin">
                <AdminCategories />
              </RoleRoute>
            }
          />

          <Route
            path="/admin/orders"
            element={
              <RoleRoute role="admin">
                <AdminOrders />
              </RoleRoute>
            }
          />

          <Route
            path="/admin/orders/:id"
            element={
              <RoleRoute role="admin">
                <StaffOrderDetails />
              </RoleRoute>
            }
          />

          <Route
            path="/admin/staff"
            element={
              <RoleRoute role="admin">
                <AdminStaff />
              </RoleRoute>
            }
          />

          <Route
            path="/admin/reviews"
            element={
              <RoleRoute role="admin">
                <AdminReviews />
              </RoleRoute>
            }
          />

          <Route
            path="/admin/*"
            element={
              <RoleRoute role="admin">
                <AdminDashboard />
              </RoleRoute>
            }
          />

          {/* Staff Layout - Sidebar stays on every staff page */}
          <Route
            path="/staff"
            element={
              <RoleRoute role="staff">
                <StaffLayout />
              </RoleRoute>
            }
          >
            <Route index element={<StaffDashboard />} />

            <Route
              path="orders"
              element={<StaffDashboard />}
            />

            <Route
              path="orders/:id"
              element={<StaffOrderDetails />}
            />

            <Route
              path="returns"
              element={<StaffReturns />}
            />

            <Route
              path="returns/:id"
              element={<StaffReturnDetails />}
            />

            <Route
              path="refunds"
              element={<RefundManagement />}
            />

            <Route
              path="exchanges"
              element={<ExchangeManagement />}
            />
          </Route>

      </Routes>

      {!isStaffRoute && <Footer />}
    </>
  );
}

function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <AppRoutes />
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;
