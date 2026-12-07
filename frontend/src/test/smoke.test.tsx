import { useState } from "react";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

function ContadorDePrueba() {
  const [count, setCount] = useState(0);

  return (
    <button type="button" onClick={() => setCount((current) => current + 1)}>
      Incrementar: {count}
    </button>
  );
}

describe("infraestructura de pruebas frontend", () => {
  it("renderiza un componente y simula una interacción del usuario", async () => {
    const user = userEvent.setup();
    render(<ContadorDePrueba />);

    await user.click(screen.getByRole("button", { name: "Incrementar: 0" }));

    expect(screen.getByRole("button", { name: "Incrementar: 1" })).toBeTruthy();
  });
});
