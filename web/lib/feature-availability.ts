export const features = {
  browse: { label: "Browse", href: "/browse", enabled: true },
  signIn: { label: "Sign in", href: "/sign-in", enabled: true },
  watchlist: { label: "Watchlist", href: "/watchlist", enabled: false },
  myBids: { label: "My bids", href: "/my-bids", enabled: false },
  sell: { label: "Sell", href: "/sell", enabled: false },
  sellerListings: { label: "Seller listings", href: "/seller-listings", enabled: false },
  receipts: { label: "Receipts", href: "/receipts", enabled: false },
  verifyReceipt: { label: "Check a receipt", href: "/verify/receipt", enabled: true },
  orders: { label: "Orders", href: "/orders", enabled: false },
  admin: { label: "Admin", href: "/admin/accounts", enabled: true },
  settings: { label: "Settings", href: "/settings", enabled: true },
};

export type MenuFeature = keyof typeof features;
