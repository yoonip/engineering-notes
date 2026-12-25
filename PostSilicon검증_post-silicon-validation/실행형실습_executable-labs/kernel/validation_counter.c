/* SPDX-License-Identifier: GPL-2.0 */
/* Software-only kernel driver: never maps or writes device registers. */
#include <linux/atomic.h>
#include <linux/fs.h>
#include <linux/init.h>
#include <linux/miscdevice.h>
#include <linux/module.h>
#include <linux/uaccess.h>
#include <linux/seq_file.h>

static atomic64_t counter = ATOMIC64_INIT(0);

static int counter_show(struct seq_file *m, void *v)
{
    seq_printf(m, "%lld\n", (long long)atomic64_read(&counter));
    return 0;
}
static int counter_open(struct inode *inode, struct file *file)
{
    return single_open(file, counter_show, NULL);
}

static ssize_t counter_write(struct file *file, const char __user *buf,
                             size_t count, loff_t *pos)
{
    char command[6];
    if (count != 4 && count != 6)
        return -EINVAL;
    if (copy_from_user(command, buf, count))
        return -EFAULT;
    if (count == 4 && !memcmp(command, "inc\n", 4))
        atomic64_inc(&counter);
    else if (count == 6 && !memcmp(command, "reset\n", 6))
        atomic64_set(&counter, 0);
    else
        return -EINVAL;
    return count;
}

static const struct file_operations counter_fops = {
    .owner = THIS_MODULE,
    .open = counter_open,
    .read = seq_read,
    .write = counter_write,
    .llseek = seq_lseek,
    .release = single_release,
};
static struct miscdevice counter_device = {
    .minor = MISC_DYNAMIC_MINOR,
    .name = "validation_counter",
    .fops = &counter_fops,
    .mode = 0600,
};
static int __init counter_init(void) { return misc_register(&counter_device); }
static void __exit counter_exit(void) { misc_deregister(&counter_device); }
module_init(counter_init);
module_exit(counter_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Software-only validation counter lab");
