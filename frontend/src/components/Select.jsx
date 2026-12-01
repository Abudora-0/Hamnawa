import * as SelectPrimitive from "@radix-ui/react-select";
import { CheckIcon, ChevronDownIcon } from "./icons";

const DEFAULT_VALUE = "default";

function Select({
  id,
  value,
  onValueChange,
  options,
  placeholder,
  disabled = false,
  ariaLabel,
}) {
  const selectedValue = value === "" ? DEFAULT_VALUE : value;

  function handleValueChange(nextValue) {
    onValueChange(nextValue === DEFAULT_VALUE ? "" : nextValue);
  }

  return (
    <SelectPrimitive.Root
      value={selectedValue}
      onValueChange={handleValueChange}
      disabled={disabled}
    >
      <SelectPrimitive.Trigger
        id={id}
        className="select-trigger"
        aria-label={ariaLabel}
      >
        <SelectPrimitive.Value placeholder={placeholder} />
        <ChevronDownIcon />
      </SelectPrimitive.Trigger>
      <SelectPrimitive.Portal>
        <SelectPrimitive.Content
          className="select-content"
          position="popper"
          sideOffset={6}
        >
          <SelectPrimitive.Viewport className="select-viewport">
            {options.map((option) => (
              <SelectPrimitive.Item
                key={option.value || DEFAULT_VALUE}
                className="select-item"
                value={option.value || DEFAULT_VALUE}
                disabled={option.disabled}
                lang={option.lang}
                dir={option.dir}
              >
                <SelectPrimitive.ItemText>
                  {option.label}
                </SelectPrimitive.ItemText>
                <SelectPrimitive.ItemIndicator className="select-item-indicator">
                  <CheckIcon />
                </SelectPrimitive.ItemIndicator>
              </SelectPrimitive.Item>
            ))}
          </SelectPrimitive.Viewport>
        </SelectPrimitive.Content>
      </SelectPrimitive.Portal>
    </SelectPrimitive.Root>
  );
}

export default Select;
