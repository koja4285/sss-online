import { redirect } from "@tanstack/react-router"
import { isAuthenticated } from "./auth"

export const requireAuth = () => {
    if (!isAuthenticated()) {
        throw redirect({
            to: "/login",
        })
    }
}
