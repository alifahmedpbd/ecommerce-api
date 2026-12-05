
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  LayoutDashboard,
  ShoppingBag,
  RotateCcw,
  Wallet,
  Repeat,
  Store,
  LogOut,
} from "lucide-react";
import { useAuth } from "../../context/AuthContext";

const menuItems = [
  {
    label: "Overview",
    icon: LayoutDashboard,
    path: "/staff",
    end: true,
  },
  {
    label: "Order Management",
    icon: ShoppingBag,
    path: "/staff/orders",
  },
  {
    label: "Return Management",
    icon: RotateCcw,
    path: "/staff/returns",
  },
  {
    label: "Refund Management",
    icon: Wallet,
    path: "/staff/refunds",
  },
  {
    label: "Exchange Management",
    icon: Repeat,
    path: "/staff/exchanges",
  },
];

export default function StaffLayout() {
  const { logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = async () => {
    try {
      await logout();
      navigate("/login");
    } catch (error) {
      console.error("Logout error:", error);
    }
  };

  return (
    <div className="min-h-screen bg-[#FAFAF9]">
      <div className="flex min-h-screen flex-col md:flex-row">

        {/* Sidebar */}
        <aside className="w-full md:w-64 shrink-0 bg-[#171717] text-white md:min-h-screen md:sticky md:top-0 md:h-screen flex flex-col">

          <div className="px-6 py-7 border-b border-white/10">
            <div className="flex items-center gap-3">
              <Store className="text-emerald-400" size={25} />

              <div>
                <h2 className="text-2xl font-bold">
                  API<span className="text-emerald-500">Store</span>
                </h2>

                <p className="text-xs text-gray-400 mt-1">
                  Staff Panel
                </p>
              </div>
            </div>
          </div>

          <nav className="flex-1 px-3 py-6 overflow-y-auto">
            <p className="text-[11px] uppercase tracking-widest text-gray-500 px-3 mb-3">
              Main Menu
            </p>

            {menuItems.map((item) => {
              const Icon = item.icon;

              return (
                <NavLink
                  key={item.label}
                  to={item.path}
                  end={item.end}
                  className={({ isActive }) =>
                    `flex items-center gap-3 px-4 py-3 rounded-lg text-sm font-medium transition mb-1 ${
                      isActive
                        ? "bg-[#047857] text-white"
                        : "text-gray-300 hover:bg-white/10 hover:text-white"
                    }`
                  }
                >
                  <Icon size={19} />
                  {item.label}
                </NavLink>
              );
            })}
          </nav>

          <div className="p-4 border-t border-white/10">
            <p className="text-xs text-gray-400 mb-3">
              API Store Staff Panel
            </p>
            <button
              type="button"
              onClick={handleLogout}
              className="flex w-full items-center gap-3 rounded-lg px-4 py-3 text-sm font-medium text-gray-300 transition hover:bg-white/10 hover:text-white"
            >
              <LogOut size={18} />
              Logout
            </button>
          </div>
        </aside>

        {/* Every staff page renders here */}
        <main className="flex-1 min-w-0 p-4 sm:p-6 lg:p-8">
          <Outlet />
        </main>

      </div>
    </div>
  );
}
