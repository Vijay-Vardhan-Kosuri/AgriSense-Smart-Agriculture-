import React, { useState } from "react";
import { useForm } from "react-hook-form";
import { AlertCircle, ArrowRight } from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import { Logo } from "../components/Logo";
import { useAuth } from "../lib/auth";
import { INDIAN_STATES } from "../lib/constants";

interface RegisterForm {
  full_name: string;
  email: string;
  mobile_number: string;
  password: string;
  preferred_language: "en" | "te";
  state: string;
  district: string;
  mandal: string;
  village: string;
}

export const RegisterPage: React.FC = () => {
  const { register: registerFarmer } = useAuth();
  const navigate = useNavigate();
  const [errorMsg, setErrorMsg] = useState("");
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<RegisterForm>({
    defaultValues: { preferred_language: "en", state: "Telangana" },
  });

  const onSubmit = async (data: RegisterForm) => {
    setErrorMsg("");
    try {
      await registerFarmer(data as unknown as Record<string, unknown>);
      navigate("/app/dashboard/farmer");
    } catch (err: any) {
      setErrorMsg(err.response?.data?.message || "Registration failed. Check all fields.");
    }
  };

  return (
    <div className="min-h-screen bg-agri-cream flex flex-col justify-center items-center px-4 py-10">
      <div className="w-full max-w-lg">
        <div className="flex justify-center mb-6">
          <Link to="/"><Logo /></Link>
        </div>
        <div className="agri-card p-6 sm:p-8">
          <h1 className="text-xl font-bold text-agri-forest">Farmer Registration</h1>
          <p className="mt-1 text-xs text-agri-subink">Create your AgriSense account to register farms, soil cards, and receive crop intelligence.</p>

          {errorMsg && (
            <div className="mt-4 flex items-center gap-2 rounded-lg border border-red-200 bg-red-50 p-3 text-xs text-red-800">
              <AlertCircle className="h-4 w-4 shrink-0" />
              <span>{errorMsg}</span>
            </div>
          )}

          <form onSubmit={handleSubmit(onSubmit)} className="mt-5 grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="sm:col-span-2">
              <label className="block text-xs font-semibold mb-1">Full Name *</label>
              <input {...register("full_name", { required: "Full name is required" })} className="agri-input" placeholder="Ramesh Naidu" />
              {errors.full_name && <p className="text-xs text-red-600 mt-1">{errors.full_name.message}</p>}
            </div>

            <div>
              <label className="block text-xs font-semibold mb-1">Email *</label>
              <input type="email" {...register("email", { required: "Email is required" })} className="agri-input" placeholder="name@example.com" />
              {errors.email && <p className="text-xs text-red-600 mt-1">{errors.email.message}</p>}
            </div>

            <div>
              <label className="block text-xs font-semibold mb-1">Mobile Number</label>
              <input {...register("mobile_number")} className="agri-input" placeholder="+91 98480 12345" />
            </div>

            <div>
              <label className="block text-xs font-semibold mb-1">Password (min 8 chars) *</label>
              <input type="password" {...register("password", { required: "Password required", minLength: 8 })} className="agri-input" />
            </div>

            <div>
              <label className="block text-xs font-semibold mb-1">Preferred Language</label>
              <select {...register("preferred_language")} className="agri-input">
                <option value="en">English</option>
                <option value="te">తెలుగు (Telugu)</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold mb-1">State *</label>
              <select {...register("state")} className="agri-input">
                {INDIAN_STATES.map((st) => <option key={st} value={st}>{st}</option>)}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold mb-1">District *</label>
              <input {...register("district", { required: "District required" })} className="agri-input" placeholder="Warangal" />
            </div>

            <div>
              <label className="block text-xs font-semibold mb-1">Mandal / Taluk</label>
              <input {...register("mandal")} className="agri-input" placeholder="Narsampet" />
            </div>

            <div>
              <label className="block text-xs font-semibold mb-1">Village</label>
              <input {...register("village")} className="agri-input" placeholder="Madannapet" />
            </div>

            <div className="sm:col-span-2 pt-2">
              <button type="submit" disabled={isSubmitting} className="agri-btn-primary w-full py-2.5">
                {isSubmitting ? "Creating Farmer Account..." : "Register & Open Farmer Dashboard"}
                <ArrowRight className="h-4 w-4" />
              </button>
            </div>
          </form>

          <p className="mt-4 text-center text-xs text-agri-subink">
            Already registered? <Link to="/login" className="text-agri-primary font-semibold hover:underline">Sign In</Link>
          </p>
        </div>
      </div>
    </div>
  );
};
