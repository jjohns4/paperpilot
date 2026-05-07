type ErrorAlertProps = {
  message: string | null;
  variant?: "error" | "success";
};

export function ErrorAlert({
  message,
  variant = "error",
}: ErrorAlertProps) {
  if (!message) {
    return null;
  }

  return <p className={`banner ${variant}`}>{message}</p>;
}
