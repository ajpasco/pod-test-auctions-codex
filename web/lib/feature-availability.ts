export const features = {
  browse: { label: "Browse", href: "/browse", enabled: false },
  signIn: { label: "Sign in", href: "/sign-in", enabled: false },
  watchlist: { label: "Watchlist", href: "/watchlist", enabled: false },
  myBids: { label: "My bids", href: "/my-bids", enabled: false },
  sell: { label: "Sell", href: "/sell", enabled: false },
  sellerListings: { label: "Seller listings", href: "/seller-listings", enabled: false },
  receipts: { label: "Receipts", href: "/receipts", enabled: false },
  verifyReceipt: { label: "Check a receipt", href: "/verify/receipt", enabled: false },
  orders: { label: "Orders", href: "/orders", enabled: false },
  settings: { label: "Settings", href: "/settings", enabled: false },
};

export type MenuFeature = keyof typeof features;
